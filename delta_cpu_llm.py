from dataclasses import dataclass
import math
import torch
import torch.nn as nn
import torch.nn.functional as F


@dataclass
class CPUDeltaConfig:
    vocab_size: int = 65
    block_size: int = 64
    n_embd: int = 96
    n_conv_pre: int = 3
    n_conv_post: int = 0
    conv_kernel: int = 4
    n_attn_heads: int = 4
    n_kv_heads: int = 1
    n_attn_layers: int = 1
    attn_scale_mode: str = "dot"  # dot | cos | learned
    attn_scale_init: float = 1.0
    n_mem_heads: int = 2
    n_persist_heads: int = 2
    mem_head_dim: int = 32
    chunk_size: int = 32
    fast_alpha_scale: float = 0.05
    persist_alpha_scale: float = 1e-4
    key_feature: str = "l2"
    tie_weights: bool = False
    memory_mlp: bool = True


class RMSNorm(nn.Module):
    def __init__(self, dim: int, eps: float = 1e-6):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(dim))
        self.eps = eps

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.weight * x * torch.rsqrt(x.pow(2).mean(dim=-1, keepdim=True) + self.eps)


class SwiGLU(nn.Module):
    def __init__(self, dim: int, hidden: int | None = None):
        super().__init__()
        hidden = hidden or ((8 * dim) // 3)
        self.w13 = nn.Linear(dim, 2 * hidden, bias=False)
        self.w2 = nn.Linear(hidden, dim, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x1, x3 = self.w13(x).chunk(2, dim=-1)
        return self.w2(F.silu(x1) * x3)


class StatefulGatedShortConvBlock(nn.Module):
    """LFM2-style gated short depthwise conv + SwiGLU with O(1) incremental step cache."""

    def __init__(self, dim: int, kernel_size: int = 4):
        super().__init__()
        self.dim = dim
        self.kernel_size = kernel_size
        self.ln = RMSNorm(dim)
        self.in_proj = nn.Linear(dim, 3 * dim, bias=False)
        self.conv = nn.Conv1d(dim, dim, kernel_size=kernel_size, groups=dim)
        self.out_proj = nn.Linear(dim, dim, bias=False)
        self.ln_mlp = RMSNorm(dim)
        self.mlp = SwiGLU(dim)

    def forward(self, x: torch.Tensor, conv_state: torch.Tensor | None = None, return_state: bool = False):
        residual = x
        b, c, h = self.in_proj(self.ln(x)).chunk(3, dim=-1)
        bh = (b * h).transpose(1, 2)  # (B, D, T)
        pad_len = self.kernel_size - 1
        if conv_state is None:
            padded = F.pad(bh, (pad_len, 0))
        else:
            padded = torch.cat([conv_state, bh], dim=-1)
        next_state = padded[:, :, -pad_len:].detach() if return_state else None
        if bh.size(-1) == 1:
            # Fast O(1) depthwise dot-product for 1-token CPU decoding
            w = self.conv.weight.squeeze(1)  # (D, K)
            y = (padded * w.unsqueeze(0)).sum(dim=-1, keepdim=True)
            if self.conv.bias is not None:
                y = y + self.conv.bias.view(1, -1, 1)
        else:
            y = self.conv(padded)
        y = y.transpose(1, 2)
        x = residual + self.out_proj(c * y)
        x = x + self.mlp(self.ln_mlp(x))
        if return_state:
            return x, next_state
        return x


class StatefulLiteGQABlock(nn.Module):
    """Single-KV-head RoPE GQA retrieval block with KV cache and precomputed RoPE table."""

    def __init__(
        self,
        dim: int,
        n_head: int = 4,
        kv_heads: int = 1,
        max_seq_len: int = 512,
        attn_scale_mode: str = "dot",
        attn_scale_init: float = 1.0,
    ):
        super().__init__()
        self.dim = dim
        self.n_head = n_head
        self.kv_heads = kv_heads
        self.head_dim = dim // n_head
        self.max_seq_len = max_seq_len
        self.attn_scale_mode = attn_scale_mode
        self.logit_scale = nn.Parameter(torch.tensor(float(attn_scale_init))) if attn_scale_mode == "learned" else None
        self.ln = RMSNorm(dim)
        self.q_proj = nn.Linear(dim, dim, bias=False)
        self.k_proj = nn.Linear(dim, kv_heads * self.head_dim, bias=False)
        self.v_proj = nn.Linear(dim, kv_heads * self.head_dim, bias=False)
        self.proj = nn.Linear(dim, dim, bias=False)
        half = self.head_dim // 2
        inv_freq = 1.0 / (10000.0 ** (torch.arange(half, dtype=torch.float32) / half))
        pos = torch.arange(max_seq_len, dtype=torch.float32)
        freqs = torch.outer(pos, inv_freq)
        self.register_buffer("rope_cos", freqs.cos()[None, None, :, :], persistent=False)
        self.register_buffer("rope_sin", freqs.sin()[None, None, :, :], persistent=False)

    def _apply_rope(self, x: torch.Tensor, pos_offset: int) -> torch.Tensor:
        seq_len = x.size(2)
        end = pos_offset + seq_len
        if end <= self.rope_cos.size(2):
            cos = self.rope_cos[:, :, pos_offset:end, :].to(dtype=x.dtype)
            sin = self.rope_sin[:, :, pos_offset:end, :].to(dtype=x.dtype)
        else:
            half = self.head_dim // 2
            inv_freq = 1.0 / (10000.0 ** (torch.arange(half, device=x.device, dtype=torch.float32) / half))
            pos = torch.arange(pos_offset, end, device=x.device, dtype=torch.float32)
            freqs = torch.outer(pos, inv_freq)
            cos = freqs.cos()[None, None, :, :].to(dtype=x.dtype)
            sin = freqs.sin()[None, None, :, :].to(dtype=x.dtype)
        half = self.head_dim // 2
        x1, x2 = x[..., :half], x[..., half:]
        return torch.cat([x1 * cos - x2 * sin, x1 * sin + x2 * cos], dim=-1)

    def forward(
        self,
        x: torch.Tensor,
        kv_cache: tuple[torch.Tensor, torch.Tensor] | None = None,
        pos_offset: int = 0,
        return_state: bool = False,
        window_size: int | None = None,
    ):
        bsz, seq_len, dim = x.shape
        z = self.ln(x)
        q = self.q_proj(z).reshape(bsz, seq_len, self.n_head, self.head_dim).transpose(1, 2)
        k = self.k_proj(z).reshape(bsz, seq_len, self.kv_heads, self.head_dim).transpose(1, 2)
        v = self.v_proj(z).reshape(bsz, seq_len, self.kv_heads, self.head_dim).transpose(1, 2)
        q = self._apply_rope(q, pos_offset)
        k = self._apply_rope(k, pos_offset)
        if kv_cache is not None:
            k = torch.cat([kv_cache[0], k], dim=2)
            v = torch.cat([kv_cache[1], v], dim=2)
            if window_size is not None and k.size(2) > window_size:
                k = k[:, :, -window_size:, :]
                v = v[:, :, -window_size:, :]
        next_cache = (k.detach(), v.detach()) if return_state else None
        k_exp = k.repeat_interleave(self.n_head // self.kv_heads, dim=1) if self.kv_heads != self.n_head else k
        v_exp = v.repeat_interleave(self.n_head // self.kv_heads, dim=1) if self.kv_heads != self.n_head else v

        sdpa_kwargs = {}
        if self.attn_scale_mode == "dot":
            sdpa_kwargs["scale"] = 1.0 / math.sqrt(self.head_dim)
        elif self.attn_scale_mode == "cos":
            q = F.normalize(q, dim=-1)
            k_exp = F.normalize(k_exp, dim=-1)
            sdpa_kwargs["scale"] = float(self.head_dim) ** 0.5 / 2.0
        elif self.attn_scale_mode == "learned":
            sdpa_kwargs["scale"] = F.softplus(self.logit_scale).item()

        if kv_cache is None:
            y = F.scaled_dot_product_attention(q, k_exp, v_exp, is_causal=True, **sdpa_kwargs)
        elif seq_len == 1:
            y = F.scaled_dot_product_attention(q, k_exp, v_exp, is_causal=False, **sdpa_kwargs)
        else:
            past_len = k.size(2) - seq_len
            mask = torch.ones(seq_len, k.size(2), dtype=torch.bool, device=x.device)
            mask[:, past_len:] = torch.tril(torch.ones(seq_len, seq_len, dtype=torch.bool, device=x.device))
            y = F.scaled_dot_product_attention(q, k_exp, v_exp, attn_mask=mask, **sdpa_kwargs)
        y = y.transpose(1, 2).reshape(bsz, seq_len, dim)
        out = x + self.proj(y)
        if return_state:
            return out, next_cache
        return out


class GatedDeltaMemoryBlock(nn.Module):
    """
    Multi-head Dual-Timescale Gated Delta Memory with exact chunkwise WY parallelization.

    Recurrence (Read-Before-Write, causal shifted next-token key k_write[t] = k[t-1]):
        o_t = M_{t-1} q_t
        M_t = gamma_t M_{t-1} (I - beta_t k_t k_t^T) + beta_t v_t k_t^T
            = gamma_t M_{t-1} + beta_t (v_t - gamma_t M_{t-1} k_t) k_t^T

    - Targeted key-specific erasure preserves orthogonal memories without global decay.
    - Dual-timescale heads separate series-local scratchpad heads from persistent heads.
    - Exact chunkwise WY triangular solve eliminates the per-token Python loop during
      training and prefill while matching 1-token O(1) incremental decoding exactly.
    """

    def __init__(
        self,
        dim: int,
        n_heads: int = 4,
        n_persist_heads: int = 2,
        head_dim: int = 16,
        chunk_size: int = 16,
        fast_alpha_scale: float = 0.05,
        persist_alpha_scale: float = 1e-4,
        key_feature: str = "relu",
        use_mlp: bool = True,
    ):
        super().__init__()
        assert 0 <= n_persist_heads <= n_heads
        self.dim = dim
        self.n_heads = n_heads
        self.n_persist_heads = n_persist_heads
        self.n_fast_heads = n_heads - n_persist_heads
        self.head_dim = head_dim
        self.chunk_size = chunk_size
        self.key_feature = key_feature
        mem_total = n_heads * head_dim

        self.ln = RMSNorm(dim)
        self.qkv_proj = nn.Linear(dim, 3 * mem_total, bias=True)
        self.gate_proj = nn.Linear(dim, 2 * n_heads + mem_total, bias=True)
        self.out_proj = nn.Linear(mem_total, dim, bias=False)
        nn.init.zeros_(self.out_proj.weight)
        # Encourage selective persistent writes while fast heads start moderately active.
        with torch.no_grad():
            self.gate_proj.bias[:n_heads].fill_(0.0)
            if self.n_persist_heads > 0:
                self.gate_proj.bias[self.n_fast_heads : n_heads].fill_(-1.0)
            self.gate_proj.bias[n_heads : 2 * n_heads].fill_(-2.0)
            self.gate_proj.bias[2 * n_heads :].fill_(0.0)

        scales = [fast_alpha_scale] * self.n_fast_heads + [persist_alpha_scale] * self.n_persist_heads
        self.register_buffer("alpha_scales", torch.tensor(scales, dtype=torch.float32).view(1, n_heads, 1))
        self.register_buffer("chunk_eye", torch.eye(chunk_size, dtype=torch.float32), persistent=False)
        self.register_buffer(
            "chunk_tril",
            torch.tril(torch.ones(chunk_size, chunk_size, dtype=torch.bool), diagonal=-1),
            persistent=False,
        )

        self.use_mlp = use_mlp
        if use_mlp:
            self.ln_mlp = RMSNorm(dim)
            self.mlp = SwiGLU(dim)

    def _feature_map(self, x: torch.Tensor) -> torch.Tensor:
        if self.key_feature == "relu":
            x = F.relu(x)
        elif self.key_feature == "silu":
            x = F.silu(x)
        elif self.key_feature == "elu":
            x = F.elu(x) + 1.0
        # Guard against all-zero vectors after ReLU
        return x / (x.norm(dim=-1, keepdim=True) + 1e-6)

    def reset_fast_state(
        self, state: tuple[torch.Tensor, torch.Tensor | None] | None
    ) -> tuple[torch.Tensor, torch.Tensor | None] | None:
        """Reset series-local scratchpad heads while preserving persistent heads."""
        if state is None:
            return None
        memory, _ = state
        new_mem = memory.clone()
        if self.n_fast_heads > 0:
            new_mem[:, : self.n_fast_heads].zero_()
        return (new_mem, None)

    def _chunk_delta_scan(
        self,
        q: torch.Tensor,
        k_write: torch.Tensor,
        v: torch.Tensor,
        beta: torch.Tensor,
        gamma: torch.Tensor,
        memory: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Exact chunkwise WY parallel Gated Delta Rule scan over (B, H, T, D)."""
        bsz, n_heads, seq_len, head_dim = q.shape
        outputs = []
        chunk = self.chunk_size

        for start in range(0, seq_len, chunk):
            end = min(start + chunk, seq_len)
            clen = end - start
            qc = q[:, :, start:end, :]          # (B, H, C, D)
            kc = k_write[:, :, start:end, :]    # (B, H, C, D)
            vc = v[:, :, start:end, :]          # (B, H, C, D)
            bc = beta[:, :, start:end]          # (B, H, C)
            gc = gamma[:, :, start:end]         # (B, H, C)

            log_g = torch.log(gc.clamp(min=1e-6)).cumsum(dim=-1)  # (B, H, C)
            g_cum = torch.exp(log_g)                              # (B, H, C)
            ones_col = torch.ones(bsz, n_heads, 1, device=q.device, dtype=q.dtype)
            zeros_col = torch.zeros(bsz, n_heads, 1, device=q.device, dtype=q.dtype)
            g_prev = torch.cat([ones_col, g_cum[:, :, :-1]], dim=-1)

            eye = self.chunk_eye[:clen, :clen].to(dtype=q.dtype)
            strict_tril = self.chunk_tril[:clen, :clen]

            log_diff = log_g.unsqueeze(-1) - log_g.unsqueeze(-2)  # (B, H, C, C)
            decay_a = torch.exp(log_diff.masked_fill(~strict_tril, 0.0)) * strict_tril
            kk = torch.matmul(kc, kc.transpose(-1, -2))           # (B, H, C, C)
            a_mat = eye + (bc.unsqueeze(-1) * decay_a * kk)

            # Right-hand side: R_i = beta_i * (v_i - g_i * (M_0 @ k_i))
            m0_k = torch.matmul(kc, memory.transpose(-1, -2))     # (B, H, C, D)
            rhs = bc.unsqueeze(-1) * (vc - g_cum.unsqueeze(-1) * m0_k)

            # Exact triangular solve: (I + A) E = R
            e_mat = torch.linalg.solve_triangular(a_mat, rhs, upper=False, unitriangular=True)

            # Outputs (Read-Before-Write): o_i = g_{i-1} M_0 q_i + sum_{j<i} (g_{i-1}/g_j) (q_i^T k_j) e_j
            log_g_prev = torch.cat([zeros_col, log_g[:, :, :-1]], dim=-1)
            log_diff_o = log_g_prev.unsqueeze(-1) - log_g.unsqueeze(-2)
            decay_o = torch.exp(log_diff_o.masked_fill(~strict_tril, 0.0)) * strict_tril
            qk = torch.matmul(qc, kc.transpose(-1, -2))
            d_mat = decay_o * qk
            m0_q = torch.matmul(qc, memory.transpose(-1, -2))
            oc = g_prev.unsqueeze(-1) * m0_q + torch.matmul(d_mat, e_mat)
            outputs.append(oc)

            # Advance memory to end of chunk: M_C = g_{C-1} M_0 + E^T diag(g_{C-1}/g_j) K
            g_last = g_cum[:, :, -1:]                                    # (B, H, 1)
            end_scale = torch.exp(log_g[:, :, -1:] - log_g)              # (B, H, C)
            memory = g_last.unsqueeze(-1) * memory + torch.matmul(
                (e_mat * end_scale.unsqueeze(-1)).transpose(-1, -2), kc
            )

        return torch.cat(outputs, dim=2), memory

    def forward(
        self,
        x: torch.Tensor,
        state: tuple[torch.Tensor, torch.Tensor | None] | None = None,
        update: bool = True,
        return_state: bool = False,
        write_mask: torch.Tensor | None = None,
    ):
        residual = x
        bsz, seq_len, _ = x.shape
        z = self.ln(x)

        q_raw, k_raw, v_raw = self.qkv_proj(z).chunk(3, dim=-1)
        q = self._feature_map(q_raw.view(bsz, seq_len, self.n_heads, self.head_dim)).transpose(1, 2)
        k = self._feature_map(k_raw.view(bsz, seq_len, self.n_heads, self.head_dim)).transpose(1, 2)
        v = v_raw.view(bsz, seq_len, self.n_heads, self.head_dim).transpose(1, 2)

        gates = self.gate_proj(z)
        beta_raw = gates[..., : self.n_heads]
        alpha_raw = gates[..., self.n_heads : 2 * self.n_heads]
        out_gate_raw = gates[..., 2 * self.n_heads :]

        if state is None:
            memory = torch.zeros(
                bsz, self.n_heads, self.head_dim, self.head_dim, device=z.device, dtype=z.dtype
            )
            last_key = None
        else:
            memory, last_key = state

        if not update:
            # Vectorized single-matmul read-only path (no Python loop)
            y = torch.matmul(q, memory.transpose(-1, -2))
            next_last_key = last_key
        else:
            beta = torch.sigmoid(beta_raw).transpose(1, 2)  # (B, H, T)
            alpha = torch.sigmoid(alpha_raw).transpose(1, 2) * self.alpha_scales.to(dtype=z.dtype)
            if write_mask is not None:
                wm = write_mask.to(device=z.device, dtype=z.dtype).unsqueeze(1)
                beta = beta * wm
                alpha = alpha * wm
            gamma = 1.0 - alpha

            if seq_len == 1:
                # Exact O(1) 1-token incremental decode step
                q0 = q[:, :, 0, :]  # (B, H, D)
                y = torch.einsum("bhij,bhj->bhi", memory, q0).unsqueeze(2)
                if last_key is not None:
                    b0 = beta[:, :, 0:1]   # (B, H, 1)
                    g0 = gamma[:, :, 0:1]  # (B, H, 1)
                    v0 = v[:, :, 0, :]     # (B, H, D)
                    pred = torch.einsum("bhij,bhj->bhi", memory, last_key)
                    err = b0 * (v0 - g0 * pred)
                    memory = g0.unsqueeze(-1) * memory + torch.einsum("bhi,bhj->bhij", err, last_key)
                next_last_key = k[:, :, 0, :]
            else:
                if last_key is None:
                    zero_k = torch.zeros(bsz, self.n_heads, 1, self.head_dim, device=z.device, dtype=z.dtype)
                    k_write = torch.cat([zero_k, k[:, :, :-1, :]], dim=2)
                    # Do not decay or write at t=0 when there is no preceding key
                    beta = beta.clone()
                    gamma = gamma.clone()
                    beta[:, :, 0] = 0.0
                    gamma[:, :, 0] = 1.0
                else:
                    k_write = torch.cat([last_key.unsqueeze(2), k[:, :, :-1, :]], dim=2)
                y, memory = self._chunk_delta_scan(q, k_write, v, beta, gamma, memory)
                next_last_key = k[:, :, -1, :]

        y = y.transpose(1, 2).reshape(bsz, seq_len, self.n_heads * self.head_dim)
        y = y * torch.sigmoid(out_gate_raw)
        x = residual + self.out_proj(y)
        if self.use_mlp:
            x = x + self.mlp(self.ln_mlp(x))
        if return_state:
            return x, (memory, next_last_key)
        return x


class CPUDeltaLM(nn.Module):
    """
    CPU-native hybrid LLM combining:
      1) Gated short convolutions (local structure, O(1) decode)
      2) Dual-Timescale Chunkwise Gated Delta Memory (fast scratchpad + persistent associative memory)
      3) Single-KV-head Lite GQA with RoPE (exact long-range copying/retrieval)
    """

    def __init__(self, config: CPUDeltaConfig):
        super().__init__()
        self.config = config
        self.tok_emb = nn.Embedding(config.vocab_size, config.n_embd)
        self.conv_pre = nn.ModuleList(
            [StatefulGatedShortConvBlock(config.n_embd, config.conv_kernel) for _ in range(config.n_conv_pre)]
        )
        self.memory_block = GatedDeltaMemoryBlock(
            dim=config.n_embd,
            n_heads=config.n_mem_heads,
            n_persist_heads=config.n_persist_heads,
            head_dim=config.mem_head_dim,
            chunk_size=config.chunk_size,
            fast_alpha_scale=config.fast_alpha_scale,
            persist_alpha_scale=config.persist_alpha_scale,
            key_feature=config.key_feature,
            use_mlp=config.memory_mlp,
        )
        self.conv_post = nn.ModuleList(
            [StatefulGatedShortConvBlock(config.n_embd, config.conv_kernel) for _ in range(config.n_conv_post)]
        )
        self.attn = nn.ModuleList(
            StatefulLiteGQABlock(
                dim=config.n_embd,
                n_head=config.n_attn_heads,
                kv_heads=config.n_kv_heads,
                max_seq_len=max(512, config.block_size * 4),
                attn_scale_mode=config.attn_scale_mode,
                attn_scale_init=config.attn_scale_init,
            )
            for _ in range(config.n_attn_layers)
        )
        self.ln_f = RMSNorm(config.n_embd)
        self.head = nn.Linear(config.n_embd, config.vocab_size, bias=False)
        self._logit_scale = 1.0
        if config.tie_weights:
            self.head.weight = self.tok_emb.weight
            self._logit_scale = 1.0 / math.sqrt(config.n_embd)

    def init_cache(self, memory_state=None) -> dict:
        return {
            "conv_pre": [None] * len(self.conv_pre),
            "memory_state": memory_state,
            "conv_post": [None] * len(self.conv_post),
            "kv_cache": [None] * len(self.attn),
            "pos_offset": 0,
        }

    def reset_session_cache(self, memory_state=None) -> dict:
        """Start a fresh generation session keeping only persistent memory heads."""
        persist_only = self.memory_block.reset_fast_state(memory_state)
        return self.init_cache(memory_state=persist_only)

    def forward(
        self,
        idx: torch.Tensor,
        memory_state=None,
        update_memory: bool = True,
        return_memory_state: bool = False,
        cache: dict | None = None,
        return_cache: bool = False,
        write_mask: torch.Tensor | None = None,
        emb_override: torch.Tensor | None = None,
    ):
        x = self.tok_emb(idx)
        if emb_override is not None:
            x = x + emb_override.to(dtype=x.dtype, device=x.device)
        seq_len = idx.size(1)

        if cache is None and not return_cache:
            for block in self.conv_pre:
                x = block(x)
            x, new_mem = self.memory_block(
                x, state=memory_state, update=update_memory, return_state=True, write_mask=write_mask
            )
            for block in self.conv_post:
                x = block(x)
            for block in self.attn:
                x = block(x)
            logits = self.head(self.ln_f(x)) * self._logit_scale
            if return_memory_state:
                return logits, new_mem
            return logits

        if cache is None:
            cache = self.init_cache(memory_state=memory_state)
        else:
            mem_in = memory_state if memory_state is not None else cache["memory_state"]
            cache = {
                "conv_pre": list(cache["conv_pre"]),
                "memory_state": mem_in,
                "conv_post": list(cache["conv_post"]),
                "kv_cache": list(cache["kv_cache"]),
                "pos_offset": cache["pos_offset"],
            }

        for i, block in enumerate(self.conv_pre):
            x, cache["conv_pre"][i] = block(x, conv_state=cache["conv_pre"][i], return_state=True)

        x, new_mem = self.memory_block(
            x, state=cache["memory_state"], update=update_memory, return_state=True, write_mask=write_mask
        )
        cache["memory_state"] = (
            new_mem[0].detach(),
            None if new_mem[1] is None else new_mem[1].detach(),
        )

        for i, block in enumerate(self.conv_post):
            x, cache["conv_post"][i] = block(x, conv_state=cache["conv_post"][i], return_state=True)

        for ai, block in enumerate(self.attn):
            x, cache["kv_cache"][ai] = block(
                x,
                kv_cache=cache["kv_cache"][ai],
                pos_offset=cache["pos_offset"],
                return_state=True,
                window_size=self.config.block_size,
            )
        cache["pos_offset"] += seq_len
        logits = self.head(self.ln_f(x)) * self._logit_scale

        if return_cache:
            return logits, cache
        if return_memory_state:
            return logits, new_mem
        return logits

    @torch.inference_mode()
    def commit_memory(
        self,
        ids: list[int],
        memory_state=None,
        surprise_threshold: float | None = 3.0,
        surprise_temp: float = 0.5,
    ):
        """
        Commit a token sequence into persistent memory.
        When surprise_threshold is set, only high-surprise transitions (unexpected facts or
        contradictions to existing memory) open the write gate, preventing routine text from
        eroding long-term memories.
        """
        state = self.memory_block.reset_fast_state(memory_state)
        bs = self.config.block_size
        for start in range(0, len(ids), bs):
            chunk = ids[start : start + bs]
            if not chunk:
                continue
            x = torch.tensor([chunk], dtype=torch.long)
            write_mask = None
            if surprise_threshold is not None and len(chunk) > 1:
                logits = self.forward(x, memory_state=state, update_memory=False)
                nll = F.cross_entropy(
                    logits[:, :-1, :].reshape(-1, logits.size(-1)),
                    x[:, 1:].reshape(-1),
                    reduction="none",
                ).view(1, -1)
                gate = torch.sigmoid((nll - surprise_threshold) / max(surprise_temp, 1e-4))
                write_mask = torch.cat([torch.zeros(1, 1, dtype=gate.dtype), gate], dim=1)
            _, state = self.forward(
                x, memory_state=state, update_memory=True, return_memory_state=True, write_mask=write_mask
            )
        return self.memory_block.reset_fast_state(state)

    @torch.inference_mode()
    def generate_cached(
        self,
        prompt_ids: list[int],
        max_new_tokens: int = 120,
        temperature: float = 0.0,
        eos_id: int | None = None,
        memory_state=None,
        update_memory: bool = True,
    ) -> tuple[list[int], str, dict]:
        """Fast prefill + O(1) incremental decoding using Conv/Delta/KV caches."""
        cache = self.reset_session_cache(memory_state)
        x = torch.tensor([prompt_ids], dtype=torch.long)
        logits, cache = self.forward(x, update_memory=update_memory, cache=cache, return_cache=True)
        generated: list[int] = []
        finish_reason = "length"
        for _ in range(max_new_tokens):
            last_logits = logits[:, -1, :]
            if temperature <= 1e-5:
                next_id = int(torch.argmax(last_logits, dim=-1).item())
            else:
                probs = F.softmax(last_logits / temperature, dim=-1)
                next_id = int(torch.multinomial(probs, num_samples=1).item())
            if eos_id is not None and next_id == eos_id:
                finish_reason = "stop"
                break
            generated.append(next_id)
            step_x = torch.tensor([[next_id]], dtype=torch.long)
            logits, cache = self.forward(step_x, update_memory=update_memory, cache=cache, return_cache=True)
        return generated, finish_reason, cache


def quantize_for_cpu(model: nn.Module) -> nn.Module:
    """Apply dynamic INT8 quantization to Linear layers for lower CPU memory bandwidth."""
    return torch.ao.quantization.quantize_dynamic(model, {nn.Linear}, dtype=torch.qint8)


def load_cpu_delta_lm_state(model: CPUDeltaLM, state_dict: dict):
    """Load checkpoint state dicts including legacy single-attention-layer format."""
    state = dict(state_dict)
    if "attn.q_proj.weight" in state and len(model.attn) > 0:
        prefixes = ["attn."]
        target_prefix = "attn.0."
        for k in list(state.keys()):
            for p in prefixes:
                if k.startswith(p):
                    state[target_prefix + k[len(p):]] = state.pop(k)
    return model.load_state_dict(state, strict=False)


@classmethod
def _cpu_delta_from_dict_hook(cls, data):
    return data
