import json
import math
import os
import pickle
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

ROOT = Path(__file__).parent
DATA_DIR = ROOT / os.environ.get("DATA_DIR", "data/shakespeare_char")
SEED = int(os.environ.get("SEED", "1337"))
RESULT_PATH = ROOT / os.environ.get("RESULT", f"arch_compare_results_seed{SEED}.json")

BLOCK_SIZE = 64
BATCH_SIZE = 8
N_LAYER = 3
import os as _os
N_EMBD = int(_os.environ.get("N_EMBD", "96"))
N_HEAD = 4
MAX_ITERS = 1500
EVAL_ITERS = 20
LR = 1e-3
DEVICE = "cpu"


def load_data():
    train = np.memmap(DATA_DIR / "train.bin", dtype=np.uint16, mode="r")
    val = np.memmap(DATA_DIR / "val.bin", dtype=np.uint16, mode="r")
    with open(DATA_DIR / "meta.pkl", "rb") as f:
        meta = pickle.load(f)
    return train, val, meta


def get_batch(data):
    ix = torch.randint(len(data) - BLOCK_SIZE, (BATCH_SIZE,))
    x = torch.stack([torch.from_numpy(data[i:i + BLOCK_SIZE].astype(np.int64)) for i in ix])
    y = torch.stack([torch.from_numpy(data[i + 1:i + 1 + BLOCK_SIZE].astype(np.int64)) for i in ix])
    return x.to(DEVICE), y.to(DEVICE)


class TransformerBlock(nn.Module):
    def __init__(self):
        super().__init__()
        self.ln1 = nn.LayerNorm(N_EMBD)
        self.attn = nn.MultiheadAttention(N_EMBD, N_HEAD, batch_first=True)
        self.ln2 = nn.LayerNorm(N_EMBD)
        self.mlp = nn.Sequential(
            nn.Linear(N_EMBD, 4 * N_EMBD),
            nn.GELU(),
            nn.Linear(4 * N_EMBD, N_EMBD),
        )

    def forward(self, x):
        z = self.ln1(x)
        mask = torch.triu(torch.ones(z.size(1), z.size(1), dtype=torch.bool, device=z.device), diagonal=1)
        attn_out, _ = self.attn(z, z, z, need_weights=False, attn_mask=mask)
        x = x + attn_out
        x = x + self.mlp(self.ln2(x))
        return x


class TinyTransformer(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.tok_emb = nn.Embedding(vocab_size, N_EMBD)
        self.pos_emb = nn.Embedding(BLOCK_SIZE, N_EMBD)
        self.blocks = nn.ModuleList([TransformerBlock() for _ in range(N_LAYER)])
        self.ln_f = nn.LayerNorm(N_EMBD)
        self.head = nn.Linear(N_EMBD, vocab_size, bias=False)

    def forward(self, idx):
        pos = torch.arange(idx.size(1), device=idx.device)
        x = self.tok_emb(idx) + self.pos_emb(pos)
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln_f(x))


def cached_fused_weight(owner, cache_name, weights, device, dtype):
    key = (device, dtype) + tuple((weight.data_ptr(), weight._version) for weight in weights)
    cached = getattr(owner, cache_name, None)
    if cached is not None and cached[0] == key:
        return cached[1]
    with torch.no_grad():
        fused = torch.cat([weight.detach() for weight in weights], dim=0).to(device=device, dtype=dtype)
    setattr(owner, cache_name, (key, fused))
    return fused


class RMSNorm(nn.Module):
    def __init__(self, dim):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(dim))

    def forward(self, x):
        return self.weight * x * torch.rsqrt(x.pow(2).mean(dim=-1, keepdim=True) + 1e-6)


class RoPEAttention(nn.Module):
    def __init__(self, n_head=N_HEAD, kv_heads=None):
        super().__init__()
        self.n_head = n_head
        self.kv_heads = kv_heads or n_head
        self.head_dim = N_EMBD // n_head
        self.q_proj = nn.Linear(N_EMBD, N_EMBD, bias=False)
        self.k_proj = nn.Linear(N_EMBD, self.kv_heads * self.head_dim, bias=False)
        self.v_proj = nn.Linear(N_EMBD, self.kv_heads * self.head_dim, bias=False)
        self.proj = nn.Linear(N_EMBD, N_EMBD, bias=False)
        half = self.head_dim // 2
        inv_freq = 1.0 / (10000 ** (torch.arange(half, dtype=torch.float32) / half))
        self.register_buffer("inv_freq", inv_freq, persistent=False)
        # positional frequencies are fixed; generation otherwise recomputes the same trig tables twice per token
        rope_positions = 512
        freqs = torch.outer(torch.arange(rope_positions, dtype=torch.float32), inv_freq)
        self.register_buffer("rope_cos_cached", freqs.cos(), persistent=False)
        self.register_buffer("rope_sin_cached", freqs.sin(), persistent=False)

    def rope_factors(self, seq_len, offset, device):
        end = offset + seq_len
        if end <= self.rope_cos_cached.size(0):
            cos = self.rope_cos_cached[offset:end][None, None, :, :]
            sin = self.rope_sin_cached[offset:end][None, None, :, :]
        else:
            pos = torch.arange(offset, end, device=device, dtype=self.inv_freq.dtype)
            freqs = torch.outer(pos, self.inv_freq)
            cos = freqs.cos()[None, None, :, :]
            sin = freqs.sin()[None, None, :, :]
        return cos, sin

    def apply_rope(self, x, offset=0, factors=None):
        half = x.size(-1) // 2
        cos, sin = factors or self.rope_factors(x.size(2), offset, x.device)
        x1, x2 = x[..., :half], x[..., half:]
        return torch.cat([x1 * cos - x2 * sin, x1 * sin + x2 * cos], dim=-1)

    def forward(self, x):
        return self.forward_with_cache(x)[0]

    def project_qkv(self, x, offset=0):
        bsz, seq_len, _ = x.shape
        if self.training:
            q_raw = self.q_proj(x)
            k_raw = self.k_proj(x)
            v_raw = self.v_proj(x)
        else:
            fused = cached_fused_weight(self, "_qkv_fused", [self.q_proj.weight, self.k_proj.weight, self.v_proj.weight], x.device, x.dtype)
            qkv = F.linear(x, fused)
            q_width = self.n_head * self.head_dim
            kv_width = self.kv_heads * self.head_dim
            q_raw, k_raw, v_raw = qkv.split([q_width, kv_width, kv_width], dim=-1)
        q = q_raw.reshape(bsz, seq_len, self.n_head, self.head_dim).transpose(1, 2)
        k = k_raw.reshape(bsz, seq_len, self.kv_heads, self.head_dim).transpose(1, 2)
        v = v_raw.reshape(bsz, seq_len, self.kv_heads, self.head_dim).transpose(1, 2)
        factors = self.rope_factors(seq_len, offset, x.device)
        q = self.apply_rope(q, offset, factors)
        k = self.apply_rope(k, offset, factors)
        if self.kv_heads != self.n_head:
            k = k.repeat_interleave(self.n_head // self.kv_heads, dim=1)
            v = v.repeat_interleave(self.n_head // self.kv_heads, dim=1)
        return q, k, v

    def forward_with_cache(self, x, cache=None):
        if cache is None:
            q, k, v = self.project_qkv(x)
            y = F.scaled_dot_product_attention(q, k, v, is_causal=True)
            next_cache = (k, v)
        else:
            q, k_new, v_new = self.project_qkv(x, offset=cache[0].size(2))
            k = torch.cat([cache[0], k_new], dim=2)
            v = torch.cat([cache[1], v_new], dim=2)
            y = F.scaled_dot_product_attention(q, k, v, is_causal=False)
            next_cache = (k, v)
        bsz, seq_len, dim = x.shape
        y = y.transpose(1, 2).reshape(bsz, seq_len, dim)
        return self.proj(y), next_cache


class SwiGLU(nn.Module):
    def __init__(self):
        super().__init__()
        hidden = (8 * N_EMBD) // 3
        self.w1 = nn.Linear(N_EMBD, hidden, bias=False)
        self.w2 = nn.Linear(hidden, N_EMBD, bias=False)
        self.w3 = nn.Linear(N_EMBD, hidden, bias=False)

    def forward(self, x):
        if self.training:
            return self.w2(F.silu(self.w1(x)) * self.w3(x))
        fused = cached_fused_weight(self, "_w13_fused", [self.w1.weight, self.w3.weight], x.device, x.dtype)
        gate, value = F.linear(x, fused).chunk(2, dim=-1)
        return self.w2(F.silu(gate) * value)


class ModernTransformerBlock(nn.Module):
    def __init__(self):
        super().__init__()
        self.ln1 = RMSNorm(N_EMBD)
        self.attn = RoPEAttention()
        self.ln2 = RMSNorm(N_EMBD)
        self.mlp = SwiGLU()

    def forward(self, x):
        x = x + self.attn(self.ln1(x))
        x = x + self.mlp(self.ln2(x))
        return x


class TinyModernTransformer(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.tok_emb = nn.Embedding(vocab_size, N_EMBD)
        self.blocks = nn.ModuleList([ModernTransformerBlock() for _ in range(N_LAYER)])
        self.ln_f = RMSNorm(N_EMBD)
        self.head = nn.Linear(N_EMBD, vocab_size, bias=False)

    def forward(self, idx):
        x = self.tok_emb(idx)
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln_f(x))


class MambaLiteBlock(nn.Module):
    """Simplified selective state-space block, not a full Mamba/Mamba-2 implementation."""

    def __init__(self):
        super().__init__()
        inner = 2 * N_EMBD
        self.inner = inner
        self.ln = nn.LayerNorm(N_EMBD)
        self.in_proj = nn.Linear(N_EMBD, inner * 5)
        self.conv = nn.Conv1d(inner, inner, kernel_size=3, groups=inner)
        self.out_proj = nn.Linear(inner, N_EMBD)

    def forward(self, x):
        residual = x
        x = self.ln(x)
        xz, a_raw, b, c, gate = self.in_proj(x).chunk(5, dim=-1)
        xz = xz.transpose(1, 2)
        xz = self.conv(F.pad(xz, (2, 0))).transpose(1, 2)
        xz = F.silu(xz)
        a = torch.sigmoid(a_raw + 2.0)
        h = torch.zeros_like(xz[:, 0])
        ys = []
        for t in range(xz.size(1)):
            h = a[:, t] * h + b[:, t] * xz[:, t]
            ys.append(c[:, t] * h)
        y = torch.stack(ys, dim=1)
        y = y * F.silu(gate)
        return residual + self.out_proj(y)


class TinyMambaLite(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.tok_emb = nn.Embedding(vocab_size, N_EMBD)
        self.blocks = nn.ModuleList([MambaLiteBlock() for _ in range(N_LAYER)])
        self.ln_f = nn.LayerNorm(N_EMBD)
        self.head = nn.Linear(N_EMBD, vocab_size, bias=False)

    def forward(self, idx):
        x = self.tok_emb(idx)
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln_f(x))


class RWKVLiteBlock(nn.Module):
    """Simplified RWKV-like token-shift and recurrent WKV block."""

    def __init__(self):
        super().__init__()
        self.ln_t = nn.LayerNorm(N_EMBD)
        self.ln_c = nn.LayerNorm(N_EMBD)
        self.mu_r = nn.Parameter(torch.ones(N_EMBD) * 0.5)
        self.mu_k = nn.Parameter(torch.ones(N_EMBD) * 0.5)
        self.mu_v = nn.Parameter(torch.ones(N_EMBD) * 0.5)
        self.r = nn.Linear(N_EMBD, N_EMBD, bias=False)
        self.k = nn.Linear(N_EMBD, N_EMBD, bias=False)
        self.v = nn.Linear(N_EMBD, N_EMBD, bias=False)
        self.o = nn.Linear(N_EMBD, N_EMBD, bias=False)
        self.decay = nn.Parameter(torch.zeros(N_EMBD))
        self.mu_rc = nn.Parameter(torch.ones(N_EMBD) * 0.5)
        self.mu_kc = nn.Parameter(torch.ones(N_EMBD) * 0.5)
        self.rc = nn.Linear(N_EMBD, N_EMBD, bias=False)
        self.kc = nn.Linear(N_EMBD, N_EMBD, bias=False)
        self.vc = nn.Linear(N_EMBD, N_EMBD, bias=False)

    @staticmethod
    def token_shift(x):
        return F.pad(x[:, :-1], (0, 0, 1, 0))

    def forward(self, x):
        z = self.ln_t(x)
        shifted = self.token_shift(z)
        r = self.r(self.mu_r * z + (1 - self.mu_r) * shifted)
        k = self.k(self.mu_k * z + (1 - self.mu_k) * shifted)
        v = self.v(self.mu_v * z + (1 - self.mu_v) * shifted)
        decay = torch.sigmoid(self.decay)
        num = torch.zeros_like(v[:, 0])
        den = torch.zeros_like(v[:, 0])
        outs = []
        for t in range(z.size(1)):
            weight = torch.exp(torch.tanh(k[:, t]) * 2.0)
            num = decay * num + weight * v[:, t]
            den = decay * den + weight
            wkv = num / (den + 1e-5)
            outs.append(torch.sigmoid(r[:, t]) * wkv)
        x = x + self.o(torch.stack(outs, dim=1))

        z = self.ln_c(x)
        shifted = self.token_shift(z)
        rc = self.rc(self.mu_rc * z + (1 - self.mu_rc) * shifted)
        kc = self.kc(self.mu_kc * z + (1 - self.mu_kc) * shifted)
        channel = torch.sigmoid(rc) * self.vc(F.relu(kc).square())
        return x + channel


class TinyRWKVLite(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.tok_emb = nn.Embedding(vocab_size, N_EMBD)
        self.blocks = nn.ModuleList([RWKVLiteBlock() for _ in range(N_LAYER)])
        self.ln_f = nn.LayerNorm(N_EMBD)
        self.head = nn.Linear(N_EMBD, vocab_size, bias=False)

    def forward(self, idx):
        x = self.tok_emb(idx)
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln_f(x))


class HyenaLiteBlock(nn.Module):
    """Simplified gated long-convolution block inspired by Hyena."""

    def __init__(self):
        super().__init__()
        inner = 2 * N_EMBD
        self.ln = nn.LayerNorm(N_EMBD)
        self.in_proj = nn.Linear(N_EMBD, inner * 3)
        self.conv = nn.Conv1d(inner, inner, kernel_size=15, groups=inner)
        self.out_proj = nn.Linear(inner, N_EMBD)

    def forward(self, x):
        residual = x
        u, v, gate = self.in_proj(self.ln(x)).chunk(3, dim=-1)
        u = u.transpose(1, 2)
        u = self.conv(F.pad(u, (14, 0))).transpose(1, 2)
        y = u * F.silu(v) * torch.sigmoid(gate)
        return residual + self.out_proj(y)


class TinyHyenaLite(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.tok_emb = nn.Embedding(vocab_size, N_EMBD)
        self.blocks = nn.ModuleList([HyenaLiteBlock() for _ in range(N_LAYER)])
        self.ln_f = nn.LayerNorm(N_EMBD)
        self.head = nn.Linear(N_EMBD, vocab_size, bias=False)

    def forward(self, idx):
        x = self.tok_emb(idx)
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln_f(x))


class GatedShortConvBlock(nn.Module):
    """LFM2-inspired gated short convolution block with a SwiGLU MLP."""

    def __init__(self, kernel_size=4, dilation=1):
        super().__init__()
        self.ln = RMSNorm(N_EMBD)
        self.in_proj = nn.Linear(N_EMBD, 3 * N_EMBD, bias=False)
        self.conv = nn.Conv1d(N_EMBD, N_EMBD, kernel_size=kernel_size, groups=N_EMBD, dilation=dilation)
        self.out_proj = nn.Linear(N_EMBD, N_EMBD, bias=False)
        self.ln_mlp = RMSNorm(N_EMBD)
        self.mlp = SwiGLU()
        self.kernel_size = kernel_size
        self.dilation = dilation

    def forward_with_cache(self, x, cache=None):
        residual = x
        b, c, h = self.in_proj(self.ln(x)).chunk(3, dim=-1)
        y = (b * h).transpose(1, 2)
        cache_len = (self.kernel_size - 1) * self.dilation
        if cache is None:
            conv_out = self.conv(F.pad(y, (cache_len, 0))).transpose(1, 2)
            if cache_len == 0:
                next_cache = y[:, :, :0]
            elif y.size(2) >= cache_len:
                next_cache = y[:, :, y.size(2) - cache_len:]
            else:
                next_cache = F.pad(y, (cache_len - y.size(2), 0))
        else:
            conv_input = torch.cat([cache, y], dim=2)
            if conv_input.size(2) == cache_len + 1:
                window = conv_input[:, :, ::self.dilation][:, :, :self.kernel_size]
                conv_out = ((window * self.conv.weight.squeeze(1).unsqueeze(0)).sum(dim=2) + self.conv.bias).unsqueeze(-1).transpose(1, 2)
            else:
                conv_out = self.conv(conv_input).transpose(1, 2)
            next_cache = conv_input[:, :, 1:]
        x = residual + self.out_proj(c * conv_out)
        return x + self.mlp(self.ln_mlp(x)), next_cache

    def forward(self, x):
        out, _ = self.forward_with_cache(x)
        return out


class TinyLFMConvOnly(nn.Module):
    def __init__(self, vocab_size, kernel_size=4, dilation=1):
        super().__init__()
        self.tok_emb = nn.Embedding(vocab_size, N_EMBD)
        self.blocks = nn.ModuleList([GatedShortConvBlock(kernel_size, dilation) for _ in range(N_LAYER)])
        self.ln_f = RMSNorm(N_EMBD)
        self.head = nn.Linear(N_EMBD, vocab_size, bias=False)

    def forward(self, idx):
        x = self.tok_emb(idx)
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln_f(x))


class TinyLFMConvWaveNet(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.tok_emb = nn.Embedding(vocab_size, N_EMBD)
        self.blocks = nn.ModuleList([
            GatedShortConvBlock(kernel_size=4, dilation=1),
            GatedShortConvBlock(kernel_size=4, dilation=2),
            GatedShortConvBlock(kernel_size=4, dilation=4),
        ])
        self.ln_f = RMSNorm(N_EMBD)
        self.head = nn.Linear(N_EMBD, vocab_size, bias=False)

    def forward(self, idx):
        x = self.tok_emb(idx)
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln_f(x))


class TinyLFMHybrid(nn.Module):
    def __init__(self, vocab_size, attention_pos=1):
        super().__init__()
        self.tok_emb = nn.Embedding(vocab_size, N_EMBD)
        blocks = []
        for i in range(N_LAYER):
            blocks.append(ModernTransformerBlock() if i == attention_pos else GatedShortConvBlock())
        self.blocks = nn.ModuleList(blocks)
        self.ln_f = RMSNorm(N_EMBD)
        self.head = nn.Linear(N_EMBD, vocab_size, bias=False)

    def forward(self, idx):
        x = self.tok_emb(idx)
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln_f(x))


class MultiScaleConvBlock(nn.Module):
    """Experimental nonlinear cascade of short and medium depthwise convolutions."""

    def __init__(self):
        super().__init__()
        self.ln = RMSNorm(N_EMBD)
        self.in_proj = nn.Linear(N_EMBD, 3 * N_EMBD, bias=False)
        self.local_conv = nn.Conv1d(N_EMBD, N_EMBD, kernel_size=3, groups=N_EMBD)
        self.mid_conv = nn.Conv1d(N_EMBD, N_EMBD, kernel_size=9, groups=N_EMBD)
        self.out_proj = nn.Linear(N_EMBD, N_EMBD, bias=False)
        self.ln_mlp = RMSNorm(N_EMBD)
        self.mlp = SwiGLU()

    def forward(self, x):
        residual = x
        b, c, h = self.in_proj(self.ln(x)).chunk(3, dim=-1)
        y = (b * h).transpose(1, 2)
        local = self.local_conv(F.pad(y, (2, 0)))
        mid = self.mid_conv(F.pad(F.silu(local), (8, 0)))
        z = (local + mid).transpose(1, 2)
        x = residual + self.out_proj(c * z)
        return x + self.mlp(self.ln_mlp(x))


class TinyMultiScaleConv(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.tok_emb = nn.Embedding(vocab_size, N_EMBD)
        self.blocks = nn.ModuleList([MultiScaleConvBlock() for _ in range(N_LAYER)])
        self.ln_f = RMSNorm(N_EMBD)
        self.head = nn.Linear(N_EMBD, vocab_size, bias=False)

    def forward(self, idx):
        x = self.tok_emb(idx)
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln_f(x))


class LiteGQABlock(nn.Module):
    """Global attention without a position-wise MLP, intended as a sparse retrieval layer."""

    def __init__(self, kv_heads=1, n_head=N_HEAD):
        super().__init__()
        self.ln = RMSNorm(N_EMBD)
        self.attn = RoPEAttention(n_head=n_head, kv_heads=kv_heads)

    def forward_with_cache(self, x, cache=None):
        out, next_cache = self.attn.forward_with_cache(self.ln(x), cache)
        return x + out, next_cache

    def forward(self, x):
        return self.forward_with_cache(x)[0]


class TinyLFMLiteGQAHybrid(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.tok_emb = nn.Embedding(vocab_size, N_EMBD)
        self.blocks = nn.ModuleList([
            GatedShortConvBlock(),
            GatedShortConvBlock(),
            LiteGQABlock(kv_heads=1),
        ])
        self.ln_f = RMSNorm(N_EMBD)
        self.head = nn.Linear(N_EMBD, vocab_size, bias=False)

    def forward(self, idx):
        x = self.tok_emb(idx)
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln_f(x))


class TinyLFMConv3LiteGQAHybrid(nn.Module):
    def __init__(self, vocab_size, n_head=N_HEAD, kernel_size=4):
        super().__init__()
        self.tok_emb = nn.Embedding(vocab_size, N_EMBD)
        self.blocks = nn.ModuleList([
            GatedShortConvBlock(kernel_size=kernel_size),
            GatedShortConvBlock(kernel_size=kernel_size),
            GatedShortConvBlock(kernel_size=kernel_size),
            LiteGQABlock(kv_heads=1, n_head=n_head),
        ])
        self.ln_f = RMSNorm(N_EMBD)
        self.head = nn.Linear(N_EMBD, vocab_size, bias=False)

    def forward(self, idx):
        x = self.tok_emb(idx)
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln_f(x))


class TitansLiteBlock(nn.Module):
    """Small Titans-inspired linear fast-weight memory updated online with a delta rule."""

    def __init__(self):
        super().__init__()
        self.ln = RMSNorm(N_EMBD)
        self.q_proj = nn.Linear(N_EMBD, N_EMBD, bias=False)
        self.k_proj = nn.Linear(N_EMBD, N_EMBD, bias=False)
        self.v_proj = nn.Linear(N_EMBD, N_EMBD, bias=False)
        self.theta_proj = nn.Linear(N_EMBD, 1)
        self.eta_proj = nn.Linear(N_EMBD, 1)
        self.alpha_proj = nn.Linear(N_EMBD, 1)
        self.out_proj = nn.Linear(N_EMBD, N_EMBD, bias=False)
        nn.init.zeros_(self.out_proj.weight)
        self.ln_mlp = RMSNorm(N_EMBD)
        self.mlp = SwiGLU()

    def forward(self, x):
        residual = x
        z = self.ln(x)
        q = F.normalize(self.q_proj(z), dim=-1)
        k = F.normalize(self.k_proj(z), dim=-1)
        v = self.v_proj(z)
        theta = torch.sigmoid(self.theta_proj(z)) * 0.1
        eta = torch.sigmoid(self.eta_proj(z))
        alpha = torch.sigmoid(self.alpha_proj(z)) * 0.1
        batch, seq_len, dim = z.shape
        memory = torch.zeros(batch, dim, dim, device=z.device, dtype=z.dtype)
        momentum = torch.zeros_like(memory)
        outputs = []
        for t in range(seq_len):
            key = k[:, t].unsqueeze(-1)
            pred = torch.bmm(memory, key).squeeze(-1)
            error = pred - v[:, t]
            grad = torch.bmm(error.unsqueeze(-1), key.transpose(1, 2))
            theta_t = theta[:, t].unsqueeze(-1)
            eta_t = eta[:, t].unsqueeze(-1)
            alpha_t = alpha[:, t].unsqueeze(-1)
            momentum = eta_t * momentum - theta_t * grad
            memory = (1.0 - alpha_t) * memory + momentum
            query = q[:, t].unsqueeze(-1)
            outputs.append(torch.bmm(memory, query).squeeze(-1))
        y = torch.stack(outputs, dim=1)
        x = residual + self.out_proj(y)
        return x + self.mlp(self.ln_mlp(x))


class TitansNextTokenMemoryBlock(nn.Module):
    """Titans-style fast weights storing causal previous-key -> current-value associations."""

    def __init__(self, memory_dim=32, alpha_scale=0.001, theta_scale=0.1, adaptive=False, token_key=False, ngram_key=False, trigram_key=False, token_value=False, sparse_key=False, vocab_size=0, random_key_dim=0):
        super().__init__()
        self.ln = RMSNorm(N_EMBD)
        self.q_proj = nn.Linear(N_EMBD, memory_dim, bias=False)
        self.k_proj = nn.Linear(N_EMBD, memory_dim, bias=False)
        self.token_key = token_key
        if token_key:
            self.q_tok_proj = nn.Linear(N_EMBD, memory_dim, bias=False)
            self.k_tok_proj = nn.Linear(N_EMBD, memory_dim, bias=False)
        self.ngram_key = ngram_key
        if ngram_key:
            self.q_prev_proj = nn.Linear(N_EMBD, memory_dim, bias=False)
            self.k_prev_proj = nn.Linear(N_EMBD, memory_dim, bias=False)
        self.trigram_key = trigram_key
        if trigram_key:
            self.q_prev2_proj = nn.Linear(N_EMBD, memory_dim, bias=False)
            self.k_prev2_proj = nn.Linear(N_EMBD, memory_dim, bias=False)
            nn.init.zeros_(self.q_prev2_proj.weight)
            nn.init.zeros_(self.k_prev2_proj.weight)
        self.v_proj = nn.Linear(N_EMBD, memory_dim, bias=False)
        self.token_value = token_value
        if token_value:
            self.v_tok_proj = nn.Linear(N_EMBD, memory_dim, bias=False)
            nn.init.zeros_(self.v_tok_proj.weight)
        self.theta_proj = nn.Linear(N_EMBD, 1)
        self.eta_proj = nn.Linear(N_EMBD, 1)
        self.alpha_proj = nn.Linear(N_EMBD, 1)
        self.out_proj = nn.Linear(memory_dim, N_EMBD, bias=False)
        nn.init.zeros_(self.out_proj.weight)
        self.ln_mlp = RMSNorm(N_EMBD)
        self.mlp = SwiGLU()
        self.memory_dim = memory_dim
        self.sparse_key = sparse_key
        self.sparse_vocab = vocab_size + 1 if sparse_key else 0
        self.random_key_dim = random_key_dim
        self.key_dim = random_key_dim if random_key_dim else memory_dim
        if random_key_dim:
            self.register_buffer("rf_weight", torch.randn(memory_dim, random_key_dim) / math.sqrt(memory_dim))
            self.register_buffer("rf_bias", torch.rand(random_key_dim) * 2 * math.pi)
        self.key_dim = self.key_dim + (2 * self.sparse_vocab if sparse_key else 0)
        if sparse_key:
            self.dense_scale = nn.Parameter(torch.tensor(1.0))
            self.sparse_scale = nn.Parameter(torch.tensor(0.5))
        self.alpha_scale = alpha_scale
        self.theta_scale = theta_scale
        self.adaptive = adaptive
        self.theta_surprise = nn.Parameter(torch.tensor(1.0))
        self.alpha_surprise = nn.Parameter(torch.tensor(1.0))

    def forward(self, x, memory=None, momentum=None, update=True, return_state=False, update_mask=None, token_input=None, token_ids=None):
        residual = x
        z = self.ln(x)
        q_raw = self.q_proj(z)
        k_raw = self.k_proj(z)
        if self.token_key and token_input is not None:
            q_raw = q_raw + self.q_tok_proj(token_input)
            k_raw = k_raw + self.k_tok_proj(token_input)
        if self.ngram_key and token_input is not None:
            prev_input = F.pad(token_input[:, :-1], (0, 0, 1, 0))
            q_raw = q_raw + self.q_prev_proj(prev_input)
            k_raw = k_raw + self.k_prev_proj(prev_input)
        if self.trigram_key and token_input is not None:
            prev_input_once = F.pad(token_input[:, :-1], (0, 0, 1, 0))
            prev2_input = F.pad(prev_input_once[:, :-1], (0, 0, 1, 0))
            q_raw = q_raw + self.q_prev2_proj(prev2_input)
            k_raw = k_raw + self.k_prev2_proj(prev2_input)
        q = F.normalize(q_raw, dim=-1)
        k = F.normalize(k_raw, dim=-1)
        if self.random_key_dim:
            q = torch.cos(torch.matmul(q, self.rf_weight) + self.rf_bias) * math.sqrt(2.0 / self.random_key_dim)
            k = torch.cos(torch.matmul(k, self.rf_weight) + self.rf_bias) * math.sqrt(2.0 / self.random_key_dim)
        q_sparse = k_sparse = None
        if self.sparse_key and token_ids is not None:
            def shifted_ids(shift):
                return F.pad(token_ids[:, :-shift], (shift, 0), value=self.sparse_vocab - 1) if shift else token_ids
            parts = []
            for shift in range(2):
                parts.append(F.one_hot(shifted_ids(shift), num_classes=self.sparse_vocab).to(q.dtype))
            sparse = torch.cat(parts, dim=-1)
            sparse = sparse / math.sqrt(2.0)
            q_sparse = sparse
            k_sparse = sparse
        v = self.v_proj(z)
        if self.token_value and token_input is not None:
            v = v + self.v_tok_proj(token_input)
        theta = torch.sigmoid(self.theta_proj(z)) * self.theta_scale
        eta = torch.sigmoid(self.eta_proj(z))
        alpha = torch.sigmoid(self.alpha_proj(z)) * self.alpha_scale
        batch, seq_len, _ = z.shape
        separate_sparse = self.sparse_key and q_sparse is not None
        if memory is None:
            if separate_sparse:
                memory = (
                    torch.zeros(batch, self.memory_dim, self.memory_dim, device=z.device, dtype=z.dtype),
                    torch.zeros(batch, self.memory_dim, q_sparse.size(-1), device=z.device, dtype=z.dtype),
                )
            else:
                memory = torch.zeros(batch, self.memory_dim, self.key_dim, device=z.device, dtype=z.dtype)
        if momentum is None:
            if separate_sparse:
                momentum = (torch.zeros_like(memory[0]), torch.zeros_like(memory[1]))
            else:
                momentum = torch.zeros_like(memory)
        outputs = []
        for t in range(seq_len):
            if separate_sparse:
                memory_dense, memory_sparse = memory
                momentum_dense, momentum_sparse = momentum
                query_dense = q[:, t].unsqueeze(-1)
                query_sparse = q_sparse[:, t].unsqueeze(-1)
                pred_read = torch.bmm(memory_dense, query_dense).squeeze(-1) + torch.bmm(memory_sparse, query_sparse).squeeze(-1)
                outputs.append(pred_read)
            else:
                query = q[:, t].unsqueeze(-1)
                outputs.append(torch.bmm(memory, query).squeeze(-1))
            if update and t > 0:
                if separate_sparse:
                    key_dense = k[:, t - 1].unsqueeze(-1)
                    key_sparse = k_sparse[:, t - 1].unsqueeze(-1)
                    pred = torch.bmm(memory_dense, key_dense).squeeze(-1) + torch.bmm(memory_sparse, key_sparse).squeeze(-1)
                else:
                    key = k[:, t - 1].unsqueeze(-1)
                    pred = torch.bmm(memory, key).squeeze(-1)
                error = pred - v[:, t]
                if not separate_sparse:
                    grad = torch.bmm(error.unsqueeze(-1), key.transpose(1, 2))
                theta_t = theta[:, t].unsqueeze(-1)
                eta_t = eta[:, t].unsqueeze(-1)
                alpha_t = alpha[:, t].unsqueeze(-1)
                if update_mask is not None:
                    active = (update_mask[:, t] & update_mask[:, t - 1]).view(batch, 1, 1).to(x.dtype)
                    theta_t = theta_t * active
                    eta_t = eta_t * active
                    alpha_t = alpha_t * active
                if self.adaptive:
                    scale = math.sqrt(self.memory_dim)
                    surprise = error.norm(dim=-1, keepdim=True).unsqueeze(-1) / scale
                    strength = pred.norm(dim=-1, keepdim=True).unsqueeze(-1) / scale
                    theta_t = torch.clamp(theta_t * (1.0 + F.softplus(self.theta_surprise) * surprise), max=0.5)
                    alpha_t = torch.clamp(alpha_t * (1.0 + F.softplus(self.alpha_surprise) * strength * surprise), max=0.2)
                if separate_sparse:
                    grad_dense = torch.bmm(error.unsqueeze(-1), key_dense.transpose(1, 2))
                    grad_sparse = torch.bmm(error.unsqueeze(-1), key_sparse.transpose(1, 2))
                    momentum_dense = eta_t * momentum_dense - theta_t * grad_dense
                    momentum_sparse = eta_t * momentum_sparse - theta_t * grad_sparse
                    memory_dense = (1.0 - alpha_t) * memory_dense + momentum_dense
                    memory_sparse = (1.0 - alpha_t) * memory_sparse + momentum_sparse
                    memory = (memory_dense, memory_sparse)
                    momentum = (momentum_dense, momentum_sparse)
                else:
                    momentum = eta_t * momentum - theta_t * grad
                    memory = (1.0 - alpha_t) * memory + momentum
        y = torch.stack(outputs, dim=1)
        x = residual + self.out_proj(y)
        x = x + self.mlp(self.ln_mlp(x))
        if return_state:
            return x, memory, momentum
        return x


class EpisodicCacheMemoryBlock(nn.Module):
    """Differentiable episodic cache with a learned null slot for irrelevant queries."""

    def __init__(self, memory_dim=32, token_key=False, ngram_key=False):
        super().__init__()
        self.ln = RMSNorm(N_EMBD)
        self.q_proj = nn.Linear(N_EMBD, memory_dim, bias=False)
        self.k_proj = nn.Linear(N_EMBD, memory_dim, bias=False)
        self.token_key = token_key
        if token_key:
            self.q_tok_proj = nn.Linear(N_EMBD, memory_dim, bias=False)
            self.k_tok_proj = nn.Linear(N_EMBD, memory_dim, bias=False)
        self.ngram_key = ngram_key
        if ngram_key:
            self.q_prev_proj = nn.Linear(N_EMBD, memory_dim, bias=False)
            self.k_prev_proj = nn.Linear(N_EMBD, memory_dim, bias=False)
        self.v_proj = nn.Linear(N_EMBD, memory_dim, bias=False)
        self.out_proj = nn.Linear(memory_dim, N_EMBD, bias=False)
        nn.init.zeros_(self.out_proj.weight)
        self.null_key = nn.Parameter(torch.randn(memory_dim) * 0.02)
        self.log_scale = nn.Parameter(torch.log(torch.tensor(8.0)))
        self.ln_mlp = RMSNorm(N_EMBD)
        self.mlp = SwiGLU()
        self.memory_dim = memory_dim

    def forward(self, x, memory=None, momentum=None, update=True, return_state=False, update_mask=None, token_input=None, token_ids=None):
        residual = x
        z = self.ln(x)
        q_raw = self.q_proj(z)
        k_raw = self.k_proj(z)
        if self.token_key and token_input is not None:
            q_raw = q_raw + self.q_tok_proj(token_input)
            k_raw = k_raw + self.k_tok_proj(token_input)
        if self.ngram_key and token_input is not None:
            prev_input = F.pad(token_input[:, :-1], (0, 0, 1, 0))
            q_raw = q_raw + self.q_prev_proj(prev_input)
            k_raw = k_raw + self.k_prev_proj(prev_input)
        q = F.normalize(q_raw, dim=-1)
        k = F.normalize(k_raw, dim=-1)
        v = self.v_proj(z)
        batch, seq_len, _ = z.shape
        if memory is None:
            keys = torch.zeros(batch, 0, self.memory_dim, device=z.device, dtype=z.dtype)
            values = torch.zeros_like(keys)
            valid = torch.zeros(batch, 0, dtype=torch.bool, device=z.device)
        else:
            keys, values, valid = memory
        outputs = []
        null_key = F.normalize(self.null_key, dim=0).view(1, 1, -1).expand(batch, 1, -1)
        null_value = torch.zeros(batch, 1, self.memory_dim, device=z.device, dtype=z.dtype)
        scale = torch.exp(self.log_scale)
        for t in range(seq_len):
            if keys.size(1):
                all_keys = torch.cat([null_key, keys], dim=1)
                all_values = torch.cat([null_value, values], dim=1)
                all_valid = torch.cat([torch.ones(batch, 1, dtype=torch.bool, device=z.device), valid], dim=1)
            else:
                all_keys = null_key
                all_values = null_value
                all_valid = torch.ones(batch, 1, dtype=torch.bool, device=z.device)
            scores = torch.bmm(all_keys, q[:, t].unsqueeze(-1)).squeeze(-1) * scale
            scores = scores.masked_fill(~all_valid, -1e4)
            weights = F.softmax(scores, dim=1)
            outputs.append(torch.bmm(weights.unsqueeze(1), all_values).squeeze(1))
            if update and t > 0:
                active = torch.ones(batch, 1, dtype=torch.bool, device=z.device)
                if update_mask is not None:
                    active = (update_mask[:, t] & update_mask[:, t - 1]).view(batch, 1)
                keys = torch.cat([keys, k[:, t - 1].unsqueeze(1)], dim=1)
                values = torch.cat([values, v[:, t].unsqueeze(1)], dim=1)
                valid = torch.cat([valid, active], dim=1)
        y = torch.stack(outputs, dim=1)
        x = residual + self.out_proj(y)
        x = x + self.mlp(self.ln_mlp(x))
        if return_state:
            return x, (keys, values, valid), momentum
        return x


def byte_token_ids(itos):
    items = itos.items() if isinstance(itos, dict) else enumerate(itos)
    return frozenset(int(index) for index, token in items if len(token) == 1 and 0x80 <= ord(token) <= 0xFF)


def prompt_episode_bias(state, prompt_ids, eos_token_id, boost, return_match=False):
    if not boost or state is None:
        return None
    mem_c = state[0][1]
    if len(mem_c) < 4:
        return None
    cache_ids = mem_c[3][0]
    size = len(prompt_ids)
    if cache_ids.numel() < size:
        return None
    prompt = torch.tensor(prompt_ids, dtype=torch.long, device=cache_ids.device)
    matches = (cache_ids.unfold(0, size, 1) == prompt).all(dim=1).nonzero(as_tuple=True)[0]
    matched_size = size
    if not matches.numel() and size > 1:
        matched_size = size - 1
        prompt = prompt[1:]
        matches = (cache_ids.unfold(0, matched_size, 1) == prompt).all(dim=1).nonzero(as_tuple=True)[0]
    if not matches.numel():
        return None
    start = int(matches[-1]) + matched_size
    end = start
    while end < cache_ids.numel() and int(cache_ids[end]) != eos_token_id:
        end += 1
    if start >= cache_ids.numel():
        return None
    bias = torch.zeros(cache_ids.numel(), dtype=torch.float32, device=cache_ids.device)
    bias[start:min(end + 1, cache_ids.numel())] = boost
    if return_match:
        return bias, {"answer_start": start, "end": end, "matches": int(matches.numel())}
    return bias


def prompt_span_episode_bias(state, prompt_ids, eos_token_id, boost, prompt_end_token_id=None, return_match=False):
    if not boost or state is None:
        return None
    mem_c = state[0][1]
    if len(mem_c) < 4:
        return None
    cache_ids = mem_c[3][0]
    if not cache_ids.numel() or not prompt_ids:
        return None
    prompt = torch.tensor(prompt_ids, dtype=torch.long, device=cache_ids.device)
    prompt_region = torch.ones(cache_ids.numel(), dtype=torch.bool, device=cache_ids.device)
    if prompt_end_token_id is not None:
        prompt_region = torch.zeros_like(prompt_region)
        episode_start = 0
        for index, token_id in enumerate(cache_ids.tolist()):
            if token_id == prompt_end_token_id:
                prompt_region[episode_start:index + 1] = True
            if token_id == eos_token_id:
                episode_start = index + 1
    match_pos = None
    # require at least two tokens so particles/scaffold tokens cannot select an episode
    for size in range(min(len(prompt_ids), cache_ids.numel()), 1, -1):
        windows = cache_ids.unfold(0, size, 1)
        candidates = []
        for offset in range(len(prompt_ids) - size + 1):
            matches = (windows == prompt[offset:offset + size]).all(dim=1).nonzero(as_tuple=True)[0]
            if prompt_end_token_id is not None and matches.numel():
                matches = matches[prompt_region.unfold(0, size, 1)[matches].all(dim=1)]
            if matches.numel():
                candidates.append((int(matches.numel()), offset, matches))
        if candidates:
            best = min(candidates, key=lambda item: (item[0], item[1]))
            matches = best[2]
            match_count = best[0]
            match_size = size
            match_pos = int(matches[-1])
            break
    if match_pos is None:
        return None
    start = match_pos
    while start > 0 and int(cache_ids[start - 1]) != eos_token_id:
        start -= 1
    end = match_pos
    while end < cache_ids.numel() and int(cache_ids[end]) != eos_token_id:
        end += 1
    if prompt_end_token_id is not None:
        for index in range(match_pos, end):
            if int(cache_ids[index]) == prompt_end_token_id:
                start = index + 1
                break
    bias = torch.zeros(cache_ids.numel(), dtype=torch.float32, device=cache_ids.device)
    bias[start:min(end + 1, cache_ids.numel())] = boost
    if return_match:
        return bias, {"answer_start": start, "end": end, "matches": match_count, "size": match_size, "offset": best[1]}
    return bias


def span_match_is_complete(prompt_ids, match, boundary_token_ids):
    end = match["offset"] + match["size"]
    return end >= len(prompt_ids) or int(prompt_ids[end]) in boundary_token_ids


class DualNextTokenMemoryBlock(nn.Module):
    """Separate fast-weight memories for contextual semantic recall and token-chain copying."""

    def __init__(self, memory_dim=64, alpha_scale=0.001, theta_scale=0.2, adaptive=True, sparse_key=False, vocab_size=0, multiscale_key=False, sparse_order=2, hybrid_key=False, repeat_key=False, copy_dim=None, context_key=False, length_key=False, token_lengths=None, copy_cache=False, cache_gate=False, hidden_key=False, hidden_key_dim=None, split_key_score=False):
        super().__init__()
        self.copy_dim = memory_dim // 2 if copy_dim is None else copy_dim
        self.semantic_dim = memory_dim - self.copy_dim
        self.ln = RMSNorm(N_EMBD)
        self.sq_proj = nn.Linear(N_EMBD, self.semantic_dim, bias=False)
        self.sk_proj = nn.Linear(N_EMBD, self.semantic_dim, bias=False)
        self.sv_proj = nn.Linear(N_EMBD, self.semantic_dim, bias=False)
        self.cq_proj = nn.Linear(N_EMBD, self.copy_dim, bias=False)
        self.ck_proj = nn.Linear(N_EMBD, self.copy_dim, bias=False)
        self.cq_prev_proj = nn.Linear(N_EMBD, self.copy_dim, bias=False)
        self.ck_prev_proj = nn.Linear(N_EMBD, self.copy_dim, bias=False)
        self.cv_proj = nn.Linear(N_EMBD, self.copy_dim, bias=False)
        self.sparse_key = sparse_key
        self.sparse_vocab = vocab_size + 1 if sparse_key else 0
        self.multiscale_key = multiscale_key
        self.sparse_order = sparse_order
        self.hybrid_key = hybrid_key
        self.repeat_key = repeat_key
        self.repeat_key_scale = 0.5
        self.hybrid_key_scale = 0.5
        self.context_key = context_key
        self.length_key = length_key
        self.copy_cache = copy_cache
        self.cache_gate = cache_gate
        self.hidden_key = hidden_key
        self.hidden_key_dim = self.copy_dim if hidden_key_dim is None else hidden_key_dim
        self.hidden_key_scale = 0.5
        self.max_copy_entries = int(_os.environ.get("MAX_COPY_ENTRIES", "4096"))
        self.copy_write_threshold = 0.5
        self.copy_write_mode = _os.environ.get("COPY_WRITE_MODE", "adaptive")
        self.semantic_write_enabled = _os.environ.get("SEMANTIC_WRITE", "1") != "0"
        self.copy_replace_strength = 0.0
        self.hidden_beta_scale = 2.0
        self.crowd_beta = True
        self.crowd_beta_factor = 8.0
        self.crowd_beta_ramp = 960
        self.split_key_score = split_key_score
        self.hidden_score_low = 0.2
        self.length_key_scale = 1.0
        if length_key:
            lengths = [1] * (self.sparse_vocab if self.sparse_vocab else vocab_size + 1) if token_lengths is None else list(token_lengths) + [1]
            self.register_buffer("token_length", torch.tensor(lengths, dtype=torch.long), persistent=False)
        self.context_dim = 32 if context_key else 0
        self.context_key_scale = 0.5
        self.context_decay = 0.8
        if context_key:
            self.cctx_proj = nn.Linear(N_EMBD, self.context_dim, bias=False)
        self.copy_key_dim = (5 if multiscale_key else sparse_order) * self.sparse_vocab if sparse_key else self.copy_dim
        if sparse_key and hybrid_key:
            self.copy_key_dim += self.copy_dim
        if sparse_key and repeat_key:
            self.copy_key_dim += 4
        if sparse_key and context_key:
            self.copy_key_dim += self.context_dim
        if sparse_key and length_key:
            self.copy_key_dim += 4
        if sparse_key and hidden_key:
            self.cz_key_proj = nn.Linear(N_EMBD, self.hidden_key_dim, bias=False)
            nn.init.zeros_(self.cz_key_proj.weight)
            if split_key_score:
                self.context_beta_proj = nn.Linear(N_EMBD, 1)
                nn.init.zeros_(self.context_beta_proj.weight)
                nn.init.constant_(self.context_beta_proj.bias, 2.0)
            self.copy_key_dim += self.hidden_key_dim
        if copy_cache:
            self.copy_null_key = nn.Parameter(torch.randn(self.copy_key_dim) * 0.02)
            self.copy_cache_logit_scale = nn.Parameter(torch.log(torch.tensor(12.0)))
        if sparse_key:
            self.cv_tok_proj = nn.Linear(N_EMBD, self.copy_dim, bias=False)
            self.cv_tok_proj.weight.data.copy_(self.cv_proj.weight)
        self.theta_proj = nn.Linear(N_EMBD, 2)
        self.eta_proj = nn.Linear(N_EMBD, 2)
        self.alpha_proj = nn.Linear(N_EMBD, 2)
        self.out_proj = nn.Linear(memory_dim, N_EMBD, bias=False)
        nn.init.zeros_(self.out_proj.weight)
        self.ln_mlp = RMSNorm(N_EMBD)
        self.mlp = SwiGLU()
        self.memory_dim = memory_dim
        self.copy_output_scale = 1.0
        # inference-time continuation chaining: boost cache entries adjacent to the previously copied one (Q23 shared-prefix fix)
        self.copy_chain_boost = float(_os.environ.get("COPY_CHAIN_BOOST", "0"))
        self.chain_prev_batched = None
        self.copy_episode_chain_ratio = float(_os.environ.get("COPY_EPISODE_CHAIN_RATIO", "4"))
        self.copy_chain_fast_read = _os.environ.get("COPY_CHAIN_FAST_READ", "1") != "0"
        self.copy_chain_direct_bypass = _os.environ.get("COPY_CHAIN_DIRECT_BYPASS", "0") != "0"
        self.copy_episode_eviction = _os.environ.get("COPY_EPISODE_EVICTION", "0") == "1"
        self.copy_episode_compaction = _os.environ.get("COPY_EPISODE_COMPACTION", "0") == "1"
        self.copy_rewrite_boost = float(_os.environ.get("COPY_REWRITE_BOOST", "0"))
        self.copy_episode_eos_token_id = int(_os.environ.get("COPY_EPISODE_EOS_TOKEN_ID", "-1"))
        self.copy_episode_prompt_end_token_id = int(_os.environ.get("COPY_EPISODE_PROMPT_END_TOKEN_ID", "-1"))
        self.copy_episode_prompt_start_token_id = int(_os.environ.get("COPY_EPISODE_PROMPT_START_TOKEN_ID", "-1"))
        self.copy_episode_separator_token_id = int(_os.environ.get("COPY_EPISODE_SEPARATOR_TOKEN_ID", "-1"))
        self.copy_require_episode_match = _os.environ.get("COPY_REQUIRE_EPISODE_MATCH", "0") == "1"
        self.copy_access_active_episode = None
        # inference-time direct copy decode: bypass vector->head decoding when a cache entry is confidently selected
        self.copy_direct_boost = float(_os.environ.get("COPY_DIRECT_BOOST", "0"))
        self.copy_direct_threshold = float(_os.environ.get("COPY_DIRECT_THRESHOLD", "0.5"))
        self.copy_direct_hidden_min = float(_os.environ.get("COPY_DIRECT_HIDDEN_MIN", "0"))
        self.copy_direct_byte_ratio = float(_os.environ.get("COPY_DIRECT_BYTE_RATIO", "2"))
        self.copy_direct_byte_token_ids = frozenset()
        self.copy_direct_last = None
        self.copy_dedupe = _os.environ.get("COPY_DEDUPE", "0") != "0"
        self.alpha_scale = alpha_scale
        self.theta_scale = theta_scale
        self.adaptive = adaptive
        self.theta_surprise = nn.Parameter(torch.tensor(1.0))
        self.alpha_surprise = nn.Parameter(torch.tensor(1.0))

    def copy_cache_parts(self, mem_c, batch, device):
        if len(mem_c) == 3:
            keys, values, valid = mem_c
            cache_token_ids = torch.full((batch, keys.size(1)), -1, dtype=torch.long, device=device)
            access = torch.zeros(batch, keys.size(1), device=device)
        elif len(mem_c) == 4:
            keys, values, valid, cache_token_ids = mem_c
            access = torch.zeros(batch, keys.size(1), device=device)
        else:
            keys, values, valid, cache_token_ids, access = mem_c
        return keys, values, valid, cache_token_ids, access

    def copy_episode_segments(self, cache_token_ids):
        ids = cache_token_ids[0].tolist()
        eos = self.copy_episode_eos_token_id
        if eos < 0:
            return []
        segments = []
        start = 0
        for index, token_id in enumerate(ids):
            if token_id == eos:
                segments.append((start, index + 1))
                start = index + 1
        if start < len(ids):
            segments.append((start, len(ids)))
        return segments

    def direct_chain_token(self, mem_c):
        if not self.copy_cache or not self.copy_chain_direct_bypass or not self.copy_chain_fast_read or not self.copy_direct_boost:
            return None
        if not self.copy_chain_boost or self.copy_episode_chain_ratio <= 1 or getattr(self, "chain_prev_batched", None) is None:
            return None
        keys, values, valid, cache_token_ids, access = self.copy_cache_parts(mem_c, 1, self.copy_null_key.device)
        nxt = self.chain_prev_batched + 1
        if keys.size(0) != 1 or not (1 <= nxt <= keys.size(1)) or not bool(valid[0, nxt - 1]):
            return None
        entry = nxt - 1
        episode_bias = getattr(self, "copy_episode_bias", None)
        if episode_bias is None or entry >= episode_bias.numel() or episode_bias[entry] <= 0:
            return None
        token_id = int(cache_token_ids[0, entry].item())
        if token_id < 0:
            return None
        boost = self.copy_direct_boost * self.copy_episode_chain_ratio
        if token_id in self.copy_direct_byte_token_ids:
            boost = boost * self.copy_direct_byte_ratio
        self.chain_prev_batched = entry + 1
        self.copy_direct_last = (token_id, 1.0, boost)
        if self.copy_access_active_episode is None:
            if self.copy_episode_eos_token_id >= 0:
                start = entry
                while start > 0 and int(cache_token_ids[0, start - 1].item()) != self.copy_episode_eos_token_id:
                    start -= 1
                end = entry
                while end < cache_token_ids.size(1) and int(cache_token_ids[0, end].item()) != self.copy_episode_eos_token_id:
                    end += 1
                access[0, start:min(end + 1, cache_token_ids.size(1))] += 1.0
                self.copy_access_active_episode = start
            else:
                access[0, entry] += 1.0
        if token_id == self.copy_episode_eos_token_id:
            self.copy_access_active_episode = None
        return token_id

    def direct_chain_episode(self, mem_c, max_tokens, eos_token_id):
        if max_tokens <= 0 or not self.copy_cache or not self.copy_chain_direct_bypass or not self.copy_chain_fast_read or not self.copy_direct_boost:
            return None
        if not self.copy_chain_boost or self.copy_episode_chain_ratio <= 1 or getattr(self, "chain_prev_batched", None) is None:
            return None
        keys, values, valid, cache_token_ids, access = self.copy_cache_parts(mem_c, 1, self.copy_null_key.device)
        nxt = self.chain_prev_batched + 1
        if keys.size(0) != 1 or not (1 <= nxt <= keys.size(1)) or not bool(valid[0, nxt - 1]):
            return None
        entry = nxt - 1
        episode_bias = getattr(self, "copy_episode_bias", None)
        if episode_bias is None or entry >= episode_bias.numel() or episode_bias[entry] <= 0:
            return None
        end = entry
        while end < cache_token_ids.size(1) and int(cache_token_ids[0, end].item()) != eos_token_id:
            end += 1
        if end >= cache_token_ids.size(1):
            return None
        if not bool(valid[0, entry:end + 1].all().item()):
            return None
        if not bool((episode_bias[entry:end + 1] > 0).all().item()):
            return None
        episode_ids = cache_token_ids[0, entry:end + 1].tolist()
        if any(token_id < 0 for token_id in episode_ids):
            return None
        answer_ids = episode_ids[:-1]
        truncated = len(answer_ids) >= max_tokens
        emitted = answer_ids[:max_tokens]
        hit_eos = not truncated
        consumed_entries = len(emitted) + (1 if hit_eos else 0)
        if self.copy_episode_eos_token_id >= 0:
            start = entry
            while start > 0 and int(cache_token_ids[0, start - 1].item()) != self.copy_episode_eos_token_id:
                start -= 1
            if self.copy_access_active_episode != start:
                access[0, start:end + 1] += 1.0
            self.copy_access_active_episode = None if hit_eos else start
        else:
            access[0, entry:entry + max(consumed_entries, 1)] += 1.0
        self.chain_prev_batched = entry + consumed_entries
        last_token = eos_token_id if hit_eos else (emitted[-1] if emitted else int(episode_ids[0]))
        boost = self.copy_direct_boost * self.copy_episode_chain_ratio
        if last_token in self.copy_direct_byte_token_ids:
            boost = boost * self.copy_direct_byte_ratio
        self.copy_direct_last = (last_token, 1.0, boost)
        return emitted, hit_eos

    def mark_copy_access(self, cache_token_ids, access, entry):
        if entry < 0 or entry >= access.size(1):
            return
        segments = self.copy_episode_segments(cache_token_ids)
        for start, end in segments:
            if start <= entry < end:
                if self.copy_access_active_episode != start:
                    access[0, start:end] += 1.0
                    self.copy_access_active_episode = start
                if int(cache_token_ids[0, entry].item()) == self.copy_episode_eos_token_id:
                    self.copy_access_active_episode = None
                return
        access[0, entry] += 1.0

    def compact_copy_episodes(self, keys, values, valid, cache_token_ids, access):
        if not self.copy_episode_compaction or keys.size(0) != 1 or self.copy_episode_prompt_end_token_id < 0:
            return keys, values, valid, cache_token_ids, access
        segments = self.copy_episode_segments(cache_token_ids)
        latest = {}
        remove = []
        ids = cache_token_ids[0].tolist()
        for index, (start, end) in enumerate(segments):
            if not end or ids[end - 1] != self.copy_episode_eos_token_id:
                continue
            episode = ids[start:end]
            while episode and episode[0] == self.copy_episode_separator_token_id:
                episode = episode[1:]
            if episode and episode[0] == self.copy_episode_prompt_start_token_id:
                episode = episode[1:]
            if self.copy_episode_prompt_end_token_id not in episode:
                continue
            prompt_end = episode.index(self.copy_episode_prompt_end_token_id) + 1
            prompt = tuple(episode[:prompt_end])
            if prompt in latest:
                old_index = latest[prompt]
                old_start, old_end = segments[old_index]
                access[0, start:end] += access[0, old_start:old_end].max() + self.copy_rewrite_boost
                remove.append(old_index)
            latest[prompt] = index
        if not remove:
            return keys, values, valid, cache_token_ids, access
        keep = torch.ones(keys.size(1), dtype=torch.bool, device=keys.device)
        for index in remove:
            start, end = segments[index]
            keep[start:end] = False
        self.copy_access_active_episode = None
        return keys[:, keep], values[:, keep], valid[:, keep], cache_token_ids[:, keep], access[:, keep]

    def evict_copy_entries(self, keys, values, valid, cache_token_ids, access):
        while keys.size(1) > self.max_copy_entries:
            if not self.copy_episode_eviction or keys.size(0) != 1:
                start = keys.size(1) - self.max_copy_entries
                self.copy_access_active_episode = None
                return keys[:, start:], values[:, start:], valid[:, start:], cache_token_ids[:, start:], access[:, start:]
            segments = self.copy_episode_segments(cache_token_ids)
            if not segments:
                start = keys.size(1) - self.max_copy_entries
                self.copy_access_active_episode = None
                return keys[:, start:], values[:, start:], valid[:, start:], cache_token_ids[:, start:], access[:, start:]
            incomplete = segments[-1][1] == cache_token_ids.size(1) and int(cache_token_ids[0, -1].item()) != self.copy_episode_eos_token_id
            candidates = segments[:-1] if incomplete else segments
            if not candidates:
                return keys, values, valid, cache_token_ids, access
            scored = [(float(access[0, start:end].max().item()), end, start) for start, end in candidates]
            _, _, evict_start = min(scored)
            evict_end = next(end for start, end in segments if start == evict_start)
            keep = torch.ones(keys.size(1), dtype=torch.bool, device=keys.device)
            keep[evict_start:evict_end] = False
            keys = keys[:, keep]
            values = values[:, keep]
            valid = valid[:, keep]
            cache_token_ids = cache_token_ids[:, keep]
            access = access[:, keep]
            self.copy_access_active_episode = None
        return keys, values, valid, cache_token_ids, access

    def forward(self, x, memory=None, momentum=None, update=True, return_state=False, update_mask=None, token_input=None, token_ids=None, semantic_update=True, copy_write_force=False, last_only=False, write_only=False):
        residual = x
        z = self.ln(x)
        fast_last_only = last_only and not update and not self.context_key
        if fast_last_only:
            # generation needs only the final memory output; sparse shifted inputs below keep prior-token context
            residual = residual[:, -1:]
            z = z[:, -1:]
        fuse_read_projections = (
            not update and not self.training and self.hidden_key and self.split_key_score
            and hasattr(self, "context_beta_proj")
        )
        hidden_context = None
        if fuse_read_projections:
            fused = cached_fused_weight(
                self, "_read_z_fused",
                [self.sq_proj.weight, self.cz_key_proj.weight, self.context_beta_proj.weight],
                z.device, z.dtype,
            )
            z_projected = F.linear(z, fused)
            sq = F.normalize(z_projected[..., :self.semantic_dim], dim=-1)
            hidden_context = F.normalize(z_projected[..., self.semantic_dim:self.semantic_dim + self.hidden_key_dim], dim=-1)
            beta_raw = z_projected[..., -1] + self.context_beta_proj.bias.squeeze(0)
            context_beta = torch.sigmoid(beta_raw) * self.hidden_beta_scale
        else:
            sq = F.normalize(self.sq_proj(z), dim=-1)
        semantic_write = update and semantic_update and self.semantic_write_enabled
        sk = F.normalize(self.sk_proj(z), dim=-1) if semantic_write else None
        sv = self.sv_proj(z) if semantic_write else None
        prev_input = F.pad(token_input[:, :-1], (0, 0, 1, 0)) if token_input is not None else torch.zeros_like(z)
        source_input = token_input if token_input is not None else z
        if fast_last_only:
            prev_input = prev_input[:, -1:]
            source_input = source_input[:, -1:]
        if not fuse_read_projections:
            context_beta = torch.ones(z.size(0), z.size(1), device=z.device, dtype=z.dtype)
            if self.hidden_key and self.split_key_score and hasattr(self, "context_beta_proj"):
                context_beta = torch.sigmoid(self.context_beta_proj(z)).squeeze(-1)
                context_beta = context_beta * self.hidden_beta_scale
        if self.sparse_key and token_ids is not None:
            shifted = [token_ids]
            for _shift in range(2):
                shifted.append(F.pad(shifted[-1][:, :-1], (1, 0), value=self.sparse_vocab - 1))
            if fast_last_only:
                shifted = [ids[:, -1:] for ids in shifted]
            hot = [F.one_hot(ids, num_classes=self.sparse_vocab).to(z.dtype) for ids in shifted]
            if self.multiscale_key:
                parts = [hot[0], hot[1], hot[0], hot[1], hot[2]]
            else:
                parts = hot[:self.sparse_order]
            if self.repeat_key:
                eq1 = (shifted[0] == shifted[1]).unsqueeze(-1).to(z.dtype)
                eq2 = (shifted[0] == shifted[2]).unsqueeze(-1).to(z.dtype)
                parts += [eq1 * self.repeat_key_scale, (1.0 - eq1) * self.repeat_key_scale, eq2 * self.repeat_key_scale, (1.0 - eq2) * self.repeat_key_scale]
            if self.length_key:
                lengths = [self.token_length[ids.clamp(max=self.token_length.numel() - 1)] for ids in shifted]
                long0 = (lengths[0] >= 2).unsqueeze(-1).to(z.dtype)
                long1 = (lengths[1] >= 2).unsqueeze(-1).to(z.dtype)
                parts += [long0 * self.length_key_scale, (1.0 - long0) * self.length_key_scale, long1 * self.length_key_scale, (1.0 - long1) * self.length_key_scale]
            scale = float(len(parts))
            sparse = torch.cat(parts, dim=-1) / math.sqrt(scale)
            cq = ck = F.normalize(sparse, dim=-1)
            if self.hidden_key:
                context = hidden_context if hidden_context is not None else F.normalize(self.cz_key_proj(z), dim=-1)
                cq = ck = F.normalize(torch.cat([context * self.hidden_key_scale, cq], dim=-1), dim=-1)
            if self.hybrid_key:
                dense_cq = F.normalize(self.cq_proj(source_input) + self.cq_prev_proj(prev_input), dim=-1)
                dense_ck = F.normalize(self.ck_proj(source_input) + self.ck_prev_proj(prev_input), dim=-1)
                cq = F.normalize(torch.cat([dense_cq * self.hybrid_key_scale, cq], dim=-1), dim=-1)
                ck = F.normalize(torch.cat([dense_ck * self.hybrid_key_scale, ck], dim=-1), dim=-1)
            if self.context_key:
                context_steps = self.cctx_proj(source_input)
                context = torch.zeros(z.size(0), self.context_dim, device=z.device, dtype=z.dtype)
                contexts = []
                for step in range(z.size(1)):
                    contexts.append(context)
                    context = self.context_decay * context + context_steps[:, step]
                context = F.normalize(torch.stack(contexts, dim=1), dim=-1)
                cq = ck = F.normalize(torch.cat([cq, context * self.context_key_scale], dim=-1), dim=-1)
            cv = self.cv_tok_proj(source_input) if update else None
        else:
            cq = F.normalize(self.cq_proj(source_input) + self.cq_prev_proj(prev_input), dim=-1)
            ck = F.normalize(self.ck_proj(source_input) + self.ck_prev_proj(prev_input), dim=-1)
            cv = self.cv_proj(z) if update else None
        if update:
            theta = torch.sigmoid(self.theta_proj(z)) * self.theta_scale
            eta = torch.sigmoid(self.eta_proj(z))
            alpha = torch.sigmoid(self.alpha_proj(z)) * self.alpha_scale
        else:
            theta = eta = alpha = None
        if last_only and not update:
            # generation uses only the final logits; with memory last, earlier memory outputs are dead
            residual = residual[:, -1:]
            z = z[:, -1:]
            sq = sq[:, -1:]
            cq = cq[:, -1:]
            context_beta = context_beta[:, -1:]
        batch, seq_len, _ = z.shape
        if memory is None:
            mem_s0 = torch.zeros(batch, self.semantic_dim, self.semantic_dim, device=z.device, dtype=z.dtype)
            if self.copy_cache:
                keys0 = torch.zeros(batch, 0, self.copy_key_dim, device=z.device, dtype=z.dtype)
                values0 = torch.zeros(batch, 0, self.copy_dim, device=z.device, dtype=z.dtype)
                valid0 = torch.zeros(batch, 0, dtype=torch.bool, device=z.device)
                cache_token_ids0 = torch.zeros(batch, 0, dtype=torch.long, device=z.device)
                access0 = torch.zeros(batch, 0, device=z.device, dtype=z.dtype)
                memory = (mem_s0, (keys0, values0, valid0, cache_token_ids0, access0))
            else:
                memory = (
                    mem_s0,
                    torch.zeros(batch, self.copy_dim, self.copy_key_dim, device=z.device, dtype=z.dtype),
                )
        if momentum is None:
            if self.copy_cache:
                momentum = (torch.zeros_like(memory[0]), torch.zeros(batch, 0, device=z.device, dtype=z.dtype))
            else:
                momentum = (torch.zeros_like(memory[0]), torch.zeros_like(memory[1]))
        mem_s, mem_c = memory
        mom_s, mom_c = momentum

        def cache_scores(query, keys, beta):
            if self.hidden_key and self.split_key_score:
                hidden_dim = self.hidden_key_dim
                hidden = torch.bmm(query[..., :hidden_dim], keys[..., :hidden_dim].transpose(1, 2))
                sparse_score = None
                if query.size(0) == 1 and query.size(1) == 1 and query.size(-1) > hidden_dim:
                    sparse_query = query[0, 0, hidden_dim:]
                    nonzero = (sparse_query != 0).nonzero(as_tuple=True)[0]
                    # sparse keys are one-hot plus a few flags, so only query nonzeros can contribute
                    if 0 < nonzero.numel() < sparse_query.numel() // 4:
                        sparse_score = (keys[0, :, hidden_dim + nonzero] * sparse_query[nonzero]).sum(dim=-1).view(1, 1, -1)
                if sparse_score is None:
                    sparse_score = torch.bmm(query[..., hidden_dim:], keys[..., hidden_dim:].transpose(1, 2))
                return sparse_score + beta.unsqueeze(-1) * hidden
            return torch.bmm(query, keys.transpose(1, 2))

        if not update:
            out_s = torch.bmm(sq, mem_s.transpose(1, 2))
            if self.copy_cache:
                keys, values, valid, cache_token_ids, access = self.copy_cache_parts(mem_c, batch, z.device)
                null_key = F.normalize(self.copy_null_key, dim=0).view(1, 1, -1).expand(batch, 1, -1)
                null_value = torch.zeros(batch, 1, self.copy_dim, device=z.device, dtype=z.dtype)
                crowd_beta = context_beta
                if keys.size(1) and getattr(self, "crowd_beta", False):
                    frac = min(max((keys.size(1) - 64) / float(self.crowd_beta_ramp), 0.0), 1.0)
                    crowd_beta = context_beta * (1.0 + (self.crowd_beta_factor - 1.0) * frac)
                null_scores = cache_scores(cq, null_key, crowd_beta)
                if keys.size(1):
                    episode_bias = getattr(self, "copy_episode_bias", None)
                    # continuation chaining in the batched read path: generation produces one token per pass,
                    # so the chain reference is the previous pass's winning entry (research-log #34)
                    chain_direct_entry = None
                    chain_next = None
                    chain_boost = self.copy_chain_boost
                    if self.copy_chain_boost and batch == 1 and getattr(self, "chain_prev_batched", None) is not None:
                        nxt = self.chain_prev_batched + 1
                        if 1 <= nxt <= keys.size(1) and bool(valid[0, nxt - 1]):
                            chain_next = nxt
                            next_entry = nxt - 1
                            if episode_bias is not None and 0 <= next_entry < episode_bias.numel() and episode_bias[next_entry] > 0:
                                chain_boost = chain_boost * self.copy_episode_chain_ratio
                                if self.copy_episode_chain_ratio > 1:
                                    chain_direct_entry = next_entry
                    fast_chain_read = chain_direct_entry is not None and seq_len == 1 and self.copy_chain_fast_read
                    scores = None
                    force_null_read = False
                    if fast_chain_read:
                        weights = torch.zeros(batch, seq_len, keys.size(1) + 1, device=z.device, dtype=z.dtype)
                        weights[:, :, chain_direct_entry + 1] = 1.0
                    else:
                        force_null_read = batch == 1 and self.copy_require_episode_match and episode_bias is None
                        if force_null_read:
                            weights = torch.zeros(batch, seq_len, keys.size(1) + 1, device=z.device, dtype=z.dtype)
                            weights[:, :, 0] = 1.0
                            self.chain_prev_batched = None
                        else:
                            entry_scores = cache_scores(cq, keys, crowd_beta)
                            if not bool(valid.all().item()):
                                entry_scores = entry_scores.masked_fill(~valid.unsqueeze(1), -1e4)
                            scores = torch.cat([null_scores, entry_scores], dim=-1) * torch.exp(self.copy_cache_logit_scale)
                            if batch == 1 and episode_bias is not None and episode_bias.numel() == keys.size(1) and getattr(self, "chain_prev_batched", None) is None:
                                scores[0, -1, 1:] = scores[0, -1, 1:] + episode_bias.to(device=scores.device, dtype=scores.dtype)
                            if chain_next is not None:
                                scores[0, -1, chain_next] = scores[0, -1, chain_next] + chain_boost
                            weights = F.softmax(scores, dim=-1)
                    read_top_w = None
                    read_top_i = None
                    if not fast_chain_read and not force_null_read and batch == 1 and seq_len == 1 and weights.size(-1) > 1:
                        read_top_w, read_top_i = weights[0, -1, 1:].max(dim=0)
                    if not fast_chain_read and not force_null_read and self.copy_chain_boost and batch == 1 and weights.size(-1) > 1:
                        top_w, top_i = (read_top_w, read_top_i) if read_top_w is not None else weights[0, -1, 1:].max(dim=0)
                        self.chain_prev_batched = int(top_i.item()) + 1 if float(top_w.item()) > 0.25 else None
                    if chain_direct_entry is not None:
                        self.chain_prev_batched = chain_direct_entry + 1
                    self.copy_direct_last = None
                    if batch == 1 and weights.size(-1) > 1:
                        self.copy_query_last = cq[0, -1].detach().clone()
                    if not fast_chain_read and not force_null_read and batch == 1 and weights.size(-1) > 1 and self.hidden_key:
                        top_w, top_i = (read_top_w, read_top_i) if read_top_w is not None else weights[0, -1, 1:].max(dim=0)
                        hidden_dim = self.hidden_key_dim
                        query = cq[0, -1]
                        key = keys[0, int(top_i.item())]
                        self.copy_score_parts_last = (
                            float((query[:hidden_dim] @ key[:hidden_dim]).item()),
                            float((query[hidden_dim:] @ key[hidden_dim:]).item()),
                        )
                    if not fast_chain_read and not force_null_read and self.copy_direct_boost and batch == 1 and weights.size(-1) > 1 and hasattr(self, "copy_token_embedding_weight"):
                        top_w, top_i = (read_top_w, read_top_i) if read_top_w is not None else weights[0, -1, 1:].max(dim=0)
                        score_parts = getattr(self, "copy_score_parts_last", None)
                        hidden_ok = score_parts is None or score_parts[0] >= self.copy_direct_hidden_min
                        if float(top_w.item()) >= self.copy_direct_threshold and hidden_ok:
                            with torch.no_grad():
                                token_id = int(cache_token_ids[0, int(top_i.item())].item())
                                if token_id < 0:
                                    token_values = getattr(self, "copy_direct_token_bank", None)
                                    if token_values is None or self.training:
                                        token_values = F.normalize(self.cv_tok_proj(self.copy_token_embedding_weight), dim=-1)
                                        if not self.training:
                                            self.copy_direct_token_bank = token_values
                                    copied = F.normalize(values[0, int(top_i.item())].unsqueeze(0), dim=-1)
                                    token_id = int((copied @ token_values.T).argmax(dim=-1).item())
                            boost = self.copy_direct_boost
                            if token_id in self.copy_direct_byte_token_ids:
                                boost = boost * self.copy_direct_byte_ratio
                            self.copy_direct_last = (token_id, float(top_w.item()), boost)
                    if chain_direct_entry is not None and self.copy_direct_boost:
                        # once locked into a matched episode, replay its stored token sequence
                        token_id = int(cache_token_ids[0, chain_direct_entry].item())
                        if token_id >= 0:
                            boost = self.copy_direct_boost * self.copy_episode_chain_ratio
                            if token_id in self.copy_direct_byte_token_ids:
                                boost = boost * self.copy_direct_byte_ratio
                            self.copy_direct_last = (token_id, 1.0, boost)
                    if chain_direct_entry is not None and batch == 1 and weights.size(-1) > 1:
                        self.mark_copy_access(cache_token_ids, access, chain_direct_entry)
                    if not fast_chain_read and getattr(self, "copy_debug", None) is not None and batch == 1 and scores is not None:
                        self.copy_debug.append((-1, scores[0, -1].detach().clone(), weights[0, -1].detach().clone()))
                    if fast_chain_read:
                        out_c = values[:, chain_direct_entry:chain_direct_entry + 1]
                    elif force_null_read:
                        out_c = torch.zeros(batch, seq_len, self.copy_dim, device=z.device, dtype=z.dtype)
                    else:
                        out_c = torch.bmm(weights[:, :, 1:], values)
                else:
                    weights = torch.softmax(null_scores * torch.exp(self.copy_cache_logit_scale), dim=-1)
                    out_c = torch.zeros(batch, seq_len, self.copy_dim, device=z.device, dtype=z.dtype)
                if self.cache_gate:
                    if keys.size(1) and fast_chain_read:
                        copy_confidence = torch.ones(batch, seq_len, device=z.device, dtype=z.dtype)
                    elif weights.size(-1) > 1:
                        if force_null_read:
                            copy_confidence = torch.zeros(batch, seq_len, device=z.device, dtype=z.dtype)
                        elif read_top_w is not None:
                            copy_confidence = read_top_w.reshape(batch, seq_len)
                        else:
                            copy_confidence = weights[:, :, 1:].max(dim=-1).values
                    else:
                        copy_confidence = torch.zeros(batch, seq_len, device=z.device, dtype=z.dtype)
                    out_s = out_s * (1.0 - copy_confidence).unsqueeze(-1)
            else:
                out_c = torch.bmm(cq, mem_c.transpose(1, 2))
            y = torch.cat([out_s, out_c * self.copy_output_scale], dim=-1)
            x = residual + self.out_proj(y)
            x = x + self.mlp(self.ln_mlp(x))
            if return_state:
                return x, memory, momentum
            return x
        copy_pending = None
        copy_pending_count = 0
        copy_base_count = 0
        if write_only and update and self.copy_cache and self.copy_write_mode == "full" and batch == 1 and not self.copy_replace_strength:
            keys, values, valid, cache_token_ids, access = self.copy_cache_parts(mem_c, batch, z.device)
            copy_base_count = keys.size(1)
            copy_pending = {"keys": [], "values": [], "valid": [], "token_ids": [], "access": []}

        def materialize_copy_pending():
            nonlocal mem_c, copy_base_count, copy_pending_count
            if copy_pending is None or copy_pending_count == 0:
                return
            keys, values, valid, cache_token_ids, access = self.copy_cache_parts(mem_c, batch, z.device)
            keys = torch.cat([keys] + copy_pending["keys"], dim=1)
            values = torch.cat([values] + copy_pending["values"], dim=1)
            valid = torch.cat([valid] + copy_pending["valid"], dim=1)
            cache_token_ids = torch.cat([cache_token_ids] + copy_pending["token_ids"], dim=1)
            access = torch.cat([access] + copy_pending["access"], dim=1)
            mem_c = (keys, values, valid, cache_token_ids, access)
            copy_base_count = keys.size(1)
            copy_pending_count = 0
            for pending in copy_pending.values():
                pending.clear()

        semantic_update = semantic_update and self.semantic_write_enabled
        outputs = []
        chain_prev = None
        for t in range(seq_len):
            if not write_only:
                out_s = torch.bmm(mem_s, sq[:, t].unsqueeze(-1)).squeeze(-1)
                if self.copy_cache:
                    keys, values, valid, cache_token_ids, access = self.copy_cache_parts(mem_c, batch, z.device)
                    null_key = F.normalize(self.copy_null_key, dim=0).view(1, 1, -1).expand(batch, 1, -1)
                    null_value = torch.zeros(batch, 1, self.copy_dim, device=z.device, dtype=z.dtype)
                    if keys.size(1):
                        all_keys = torch.cat([null_key, keys], dim=1)
                        all_values = torch.cat([null_value, values], dim=1)
                        all_valid = torch.cat([torch.ones(batch, 1, dtype=torch.bool, device=z.device), valid], dim=1)
                    else:
                        all_keys = null_key
                        all_values = null_value
                        all_valid = torch.ones(batch, 1, dtype=torch.bool, device=z.device)
                    scores = cache_scores(cq[:, t].unsqueeze(1), all_keys, context_beta[:, t].unsqueeze(1)).squeeze(1) * torch.exp(self.copy_cache_logit_scale)
                    scores = scores.masked_fill(~all_valid, -1e4)
                    if self.copy_chain_boost and chain_prev is not None and batch == 1:
                        nxt = chain_prev + 1
                        if 1 <= nxt < scores.size(1) and all_valid[0, nxt]:
                            scores[0, nxt] = scores[0, nxt] + self.copy_chain_boost
                    weights = F.softmax(scores, dim=1)
                    if getattr(self, "copy_debug", None) is not None and batch == 1:
                        self.copy_debug.append((t, scores[0].detach().clone(), weights[0].detach().clone()))
                    if self.copy_chain_boost and batch == 1 and weights.size(1) > 1:
                        top_w, top_i = weights[0, 1:].max(dim=0)
                        chain_prev = int(top_i.item()) + 1 if float(top_w.item()) > 0.25 else None
                    out_c = torch.bmm(weights.unsqueeze(1), all_values).squeeze(1)
                    if self.cache_gate:
                        copy_confidence = weights[:, 1:].max(dim=1).values if weights.size(1) > 1 else torch.zeros(batch, device=z.device, dtype=z.dtype)
                        out_s = out_s * (1.0 - copy_confidence).unsqueeze(-1)
                else:
                    out_c = torch.bmm(mem_c, cq[:, t].unsqueeze(-1)).squeeze(-1)
                outputs.append(torch.cat([out_s, out_c * self.copy_output_scale], dim=-1))
            if update and t > 0:
                if semantic_update:
                    key_s = sk[:, t - 1].unsqueeze(-1)
                    pred_s = torch.bmm(mem_s, key_s).squeeze(-1)
                    error_s = pred_s - sv[:, t]
                    grad_s = torch.bmm(error_s.unsqueeze(-1), key_s.transpose(1, 2))
                key_c = ck[:, t - 1].unsqueeze(-1)
                if self.copy_cache:
                    keys, values, valid, cache_token_ids, access = self.copy_cache_parts(mem_c, batch, z.device)
                    if self.copy_write_mode != "full":
                        null_key = F.normalize(self.copy_null_key, dim=0).view(1, 1, -1).expand(batch, 1, -1)
                        query = key_c.transpose(1, 2)
                        beta = context_beta[:, t - 1].unsqueeze(1)
                        null_scores = cache_scores(query, null_key, beta).squeeze(1)
                        if keys.size(1):
                            entry_scores = cache_scores(query, keys, beta).squeeze(1)
                            scores = torch.cat([null_scores, entry_scores], dim=1) * torch.exp(self.copy_cache_logit_scale)
                            scores[:, 1:] = scores[:, 1:].masked_fill(~valid, -1e4)
                        else:
                            scores = null_scores * torch.exp(self.copy_cache_logit_scale)
                        weights = F.softmax(scores, dim=1)
                        if keys.size(1):
                            pred_c = torch.bmm(weights[:, 1:].unsqueeze(1), values).squeeze(1)
                        else:
                            pred_c = torch.zeros(batch, self.copy_dim, device=z.device, dtype=z.dtype)
                        error_c = pred_c - cv[:, t]
                else:
                    pred_c = torch.bmm(mem_c, key_c).squeeze(-1)
                    error_c = pred_c - cv[:, t]
                    grad_c = torch.bmm(error_c.unsqueeze(-1), key_c.transpose(1, 2))
                theta_t = theta[:, t].unsqueeze(-1)
                eta_t = eta[:, t].unsqueeze(-1)
                alpha_t = alpha[:, t].unsqueeze(-1)
                if update_mask is not None:
                    active = (update_mask[:, t] & update_mask[:, t - 1]).view(batch, 1, 1).to(x.dtype)
                    theta_t = theta_t * active
                    eta_t = eta_t * active
                    alpha_t = alpha_t * active
                theta_s = theta_t[:, 0:1]
                theta_c = theta_t[:, 1:2]
                eta_s = eta_t[:, 0:1]
                eta_c = eta_t[:, 1:2]
                alpha_s = alpha_t[:, 0:1]
                alpha_c = alpha_t[:, 1:2]
                if self.adaptive:
                    if semantic_update:
                        scale_s = math.sqrt(self.semantic_dim)
                        surprise_s = error_s.norm(dim=-1, keepdim=True).unsqueeze(-1) / scale_s
                        strength_s = pred_s.norm(dim=-1, keepdim=True).unsqueeze(-1) / scale_s
                        theta_s = torch.clamp(theta_s * (1.0 + F.softplus(self.theta_surprise) * surprise_s), max=0.5)
                        alpha_s = torch.clamp(alpha_s * (1.0 + F.softplus(self.alpha_surprise) * strength_s * surprise_s), max=0.2)
                    if self.copy_write_mode != "full":
                        scale_c = math.sqrt(self.copy_dim)
                        surprise_c = error_c.norm(dim=-1, keepdim=True).unsqueeze(-1) / scale_c
                        strength_c = pred_c.norm(dim=-1, keepdim=True).unsqueeze(-1) / scale_c
                        theta_c = torch.clamp(theta_c * (1.0 + F.softplus(self.theta_surprise) * surprise_c), max=0.5)
                        alpha_c = torch.clamp(alpha_c * (1.0 + F.softplus(self.alpha_surprise) * strength_c * surprise_c), max=0.2)
                if semantic_update:
                    mom_s = eta_s * mom_s - theta_s * grad_s
                    mem_s = (1.0 - alpha_s) * mem_s + mom_s
                if self.copy_cache:
                    keys, values, valid, cache_token_ids, access = self.copy_cache_parts(mem_c, batch, z.device)
                    new_key = ck[:, t - 1]
                    new_value = cv[:, t]
                    if self.copy_write_mode == "full":
                        write_gate = torch.ones(batch, device=z.device, dtype=z.dtype)
                    else:
                        write_gate = (theta_c.squeeze(-1).squeeze(-1) / self.theta_scale).clamp(max=1.0)
                    if update_mask is not None:
                        write_gate = write_gate * active.view(batch).to(z.dtype)
                    if keys.size(1) and self.copy_replace_strength:
                        similarity = torch.bmm(keys, new_key.unsqueeze(-1)).squeeze(-1).clamp(min=0.0, max=1.0)
                        replacement = similarity.pow(8) * valid.to(z.dtype)
                        values = values * (1.0 - self.copy_replace_strength * replacement).unsqueeze(-1)
                    if copy_write_force:
                        active_entries = torch.ones(batch, 1, dtype=torch.bool, device=z.device)
                    else:
                        active_entries = (write_gate > self.copy_write_threshold).unsqueeze(1)
                    if token_ids is None:
                        new_cache_token_id = torch.full((batch,), -1, dtype=torch.long, device=z.device)
                    else:
                        new_cache_token_id = token_ids[:, t]
                    if copy_pending is not None:
                        copy_pending["keys"].append(new_key.unsqueeze(1))
                        copy_pending["values"].append((new_value * write_gate.unsqueeze(-1)).unsqueeze(1))
                        copy_pending["valid"].append(active_entries)
                        copy_pending["token_ids"].append(new_cache_token_id.unsqueeze(1))
                        copy_pending["access"].append(torch.zeros(batch, 1, device=z.device, dtype=z.dtype))
                        copy_pending_count += 1
                        episode_end = batch == 1 and int(new_cache_token_id[0].item()) == self.copy_episode_eos_token_id
                        if episode_end or copy_base_count + copy_pending_count > self.max_copy_entries:
                            materialize_copy_pending()
                            keys, values, valid, cache_token_ids, access = self.copy_cache_parts(mem_c, batch, z.device)
                            if episode_end:
                                keys, values, valid, cache_token_ids, access = self.compact_copy_episodes(keys, values, valid, cache_token_ids, access)
                            keys, values, valid, cache_token_ids, access = self.evict_copy_entries(keys, values, valid, cache_token_ids, access)
                            mem_c = (keys, values, valid, cache_token_ids, access)
                            copy_base_count = keys.size(1)
                    else:
                        keys = torch.cat([keys, new_key.unsqueeze(1)], dim=1)
                        values = torch.cat([values, (new_value * write_gate.unsqueeze(-1)).unsqueeze(1)], dim=1)
                        valid = torch.cat([valid, active_entries], dim=1)
                        cache_token_ids = torch.cat([cache_token_ids, new_cache_token_id.unsqueeze(1)], dim=1)
                        access = torch.cat([access, torch.zeros(batch, 1, device=z.device, dtype=z.dtype)], dim=1)
                        if batch == 1 and int(new_cache_token_id[0].item()) == self.copy_episode_eos_token_id:
                            keys, values, valid, cache_token_ids, access = self.compact_copy_episodes(keys, values, valid, cache_token_ids, access)
                        keys, values, valid, cache_token_ids, access = self.evict_copy_entries(keys, values, valid, cache_token_ids, access)
                        mem_c = (keys, values, valid, cache_token_ids, access)
                else:
                    mom_c = eta_c * mom_c - theta_c * grad_c
                    mem_c = (1.0 - alpha_c) * mem_c + mom_c
        if copy_pending is not None:
            materialize_copy_pending()
        if self.copy_cache and batch == 1 and self.copy_dedupe:
            keys, values, valid, cache_token_ids, access = self.copy_cache_parts(mem_c, batch, z.device)
            flat_keys = keys[0]
            flat_valid = valid[0]
            if flat_keys.size(0):
                keep = torch.ones_like(flat_valid)
                similarity = flat_keys @ flat_keys.transpose(0, 1)
                for index in range(flat_keys.size(0)):
                    if not flat_valid[index]:
                        keep[index] = False
                    elif bool((similarity[index, index + 1:] > 0.999).any()):
                        keep[index] = False
                mem_c = (flat_keys[keep].unsqueeze(0), values[0][keep].unsqueeze(0), flat_valid[keep].unsqueeze(0), cache_token_ids[0][keep].unsqueeze(0), access[0][keep].unsqueeze(0))
        if write_only:
            # write-only callers discard logits; output projection/MLP cannot affect the write recurrence
            x = residual
        else:
            y = torch.stack(outputs, dim=1)
            x = residual + self.out_proj(y)
            x = x + self.mlp(self.ln_mlp(x))
        if return_state:
            return x, (mem_s, mem_c), (mom_s, mom_c)
        return x


class TinyConvGqaNextMemory(nn.Module):
    def __init__(self, vocab_size, memory_dim=32, alpha_scale=0.001, theta_scale=0.1, adaptive=False, token_key=False, memory_after_attention=False, ngram_key=False, trigram_key=False, token_value=False, sparse_key=False, random_key_dim=0, multiscale_key=False, sparse_order=2, hybrid_key=False, repeat_key=False, copy_dim=None, context_key=False, length_key=False, token_lengths=None, copy_cache=False, cache_gate=False, hidden_key=False, hidden_key_dim=None, split_key_score=False, memory_kind="fast"):
        super().__init__()
        self.tok_emb = nn.Embedding(vocab_size, N_EMBD)
        if memory_kind == "cache":
            memory_block = EpisodicCacheMemoryBlock(memory_dim=memory_dim, token_key=token_key, ngram_key=ngram_key)
        elif memory_kind == "dual":
            memory_block = DualNextTokenMemoryBlock(memory_dim=memory_dim, alpha_scale=alpha_scale, theta_scale=theta_scale, adaptive=adaptive, sparse_key=sparse_key, vocab_size=vocab_size, multiscale_key=multiscale_key, sparse_order=sparse_order, hybrid_key=hybrid_key, repeat_key=repeat_key, copy_dim=copy_dim, context_key=context_key, length_key=length_key, token_lengths=token_lengths, copy_cache=copy_cache, cache_gate=cache_gate, hidden_key=hidden_key, hidden_key_dim=hidden_key_dim, split_key_score=split_key_score)
        else:
            memory_block = TitansNextTokenMemoryBlock(memory_dim=memory_dim, alpha_scale=alpha_scale, theta_scale=theta_scale, adaptive=adaptive, token_key=token_key, ngram_key=ngram_key, trigram_key=trigram_key, token_value=token_value, sparse_key=sparse_key, vocab_size=vocab_size, random_key_dim=random_key_dim)
        if isinstance(memory_block, DualNextTokenMemoryBlock) and hasattr(memory_block, "cv_tok_proj"):
            memory_block.copy_token_embedding_weight = self.tok_emb.weight.detach()
        attention_block = LiteGQABlock(kv_heads=1)
        self.memory_after_attention = memory_after_attention
        if memory_after_attention:
            self.blocks = nn.ModuleList([GatedShortConvBlock(), GatedShortConvBlock(), GatedShortConvBlock(), attention_block, memory_block])
        else:
            self.blocks = nn.ModuleList([GatedShortConvBlock(), GatedShortConvBlock(), GatedShortConvBlock(), memory_block, attention_block])
        self.ln_f = RMSNorm(N_EMBD)
        self.head = nn.Linear(N_EMBD, vocab_size, bias=False)
        self.incremental_decode = _os.environ.get("INCREMENTAL_DECODE", "0") != "0"
        self.decode_cache = None

    def forward_incremental(self, idx, memory_state=None, update_mask=None, semantic_update=True, copy_write_force=False, write_only=False):
        token_input = self.tok_emb(idx)
        memory = momentum = None
        if memory_state is not None:
            memory, momentum = memory_state
        cached = self.decode_cache
        cache_hit = (
            cached is not None
            and cached["ids"].numel() + 1 == idx.size(1)
            and torch.equal(cached["ids"], idx[0, :-1])
        )
        x = token_input[:, -1:] if cache_hit else token_input
        conv_caches = []
        attention_cache = None
        direct_source = None
        conv_index = 0
        for block in self.blocks:
            if isinstance(block, GatedShortConvBlock):
                old_cache = cached["conv"][conv_index] if cache_hit else None
                x, conv_cache = block.forward_with_cache(x, old_cache)
                conv_caches.append(conv_cache)
                conv_index += 1
            elif isinstance(block, LiteGQABlock):
                x, attention_cache = block.forward_with_cache(x, cached["attn"] if cache_hit else None)
            elif isinstance(block, (TitansNextTokenMemoryBlock, EpisodicCacheMemoryBlock, DualNextTokenMemoryBlock)):
                direct_source = block if isinstance(block, DualNextTokenMemoryBlock) else direct_source
                kwargs = {}
                if isinstance(block, DualNextTokenMemoryBlock):
                    kwargs = {"semantic_update": semantic_update, "copy_write_force": copy_write_force, "write_only": write_only, "last_only": True}
                if x.size(1) > 1:
                    x = x[:, -1:]
                x, memory, momentum = block(
                    x,
                    memory=memory,
                    momentum=momentum,
                    update=False,
                    return_state=True,
                    update_mask=update_mask,
                    token_input=token_input,
                    token_ids=idx,
                    **kwargs,
                )
            else:
                x = block(x)
        self.decode_cache = {"ids": idx[0].detach().clone(), "conv": conv_caches, "attn": attention_cache}
        logits = self.head(self.ln_f(x))
        if direct_source is not None:
            direct = getattr(direct_source, "copy_direct_last", None)
            if direct is not None and direct_source.copy_direct_boost:
                token_id, confidence = direct[:2]
                boost = direct[2] if len(direct) > 2 else direct_source.copy_direct_boost
                logits[0, -1, token_id] = logits[0, -1, token_id] + boost * confidence
        return logits

    def forward(self, idx, memory_state=None, update_memory=True, return_memory_state=False, update_mask=None, semantic_update=True, copy_write_force=False, last_only=False, write_only=False):
        if (
            self.incremental_decode
            and not update_memory
            and not return_memory_state
            and last_only
            and self.memory_after_attention
            and idx.size(0) == 1
        ):
            return self.forward_incremental(idx, memory_state=memory_state, update_mask=update_mask, semantic_update=semantic_update, copy_write_force=copy_write_force, write_only=write_only)
        token_input = self.tok_emb(idx)
        x = token_input
        memory = momentum = None
        if memory_state is not None:
            memory, momentum = memory_state
        new_state = None
        direct_source = None
        for block in self.blocks:
            if isinstance(block, (TitansNextTokenMemoryBlock, EpisodicCacheMemoryBlock, DualNextTokenMemoryBlock)):
                direct_source = block if isinstance(block, DualNextTokenMemoryBlock) else direct_source
                kwargs = {}
                if isinstance(block, DualNextTokenMemoryBlock):
                    kwargs = {"semantic_update": semantic_update, "copy_write_force": copy_write_force, "write_only": write_only}
                    if last_only and self.memory_after_attention:
                        kwargs["last_only"] = True
                x, memory, momentum = block(
                    x,
                    memory=memory,
                    momentum=momentum,
                    update=update_memory,
                    return_state=True,
                    update_mask=update_mask,
                    token_input=token_input,
                    token_ids=idx,
                    **kwargs,
                )
                new_state = (memory, momentum)
            else:
                x = block(x)
        if write_only:
            logits = x.new_empty((idx.size(0), 0, self.head.out_features))
        else:
            logits = self.head(self.ln_f(x))
        if not update_memory and direct_source is not None and idx.size(0) == 1:
            direct = getattr(direct_source, "copy_direct_last", None)
            if direct is not None and direct_source.copy_direct_boost:
                token_id, confidence = direct[:2]
                boost = direct[2] if len(direct) > 2 else direct_source.copy_direct_boost
                logits[0, -1, token_id] = logits[0, -1, token_id] + boost * confidence
        if return_memory_state:
            return logits, new_state
        return logits


class TinyConvNextMemory(nn.Module):
    def __init__(self, vocab_size, memory_dim=32):
        super().__init__()
        self.tok_emb = nn.Embedding(vocab_size, N_EMBD)
        self.blocks = nn.ModuleList([
            GatedShortConvBlock(),
            GatedShortConvBlock(),
            GatedShortConvBlock(),
            TitansNextTokenMemoryBlock(memory_dim=memory_dim),
        ])
        self.ln_f = RMSNorm(N_EMBD)
        self.head = nn.Linear(N_EMBD, vocab_size, bias=False)

    def forward(self, idx):
        x = self.tok_emb(idx)
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln_f(x))


class TinyConvGqaTitans(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.tok_emb = nn.Embedding(vocab_size, N_EMBD)
        self.blocks = nn.ModuleList([
            GatedShortConvBlock(),
            GatedShortConvBlock(),
            GatedShortConvBlock(),
            TitansLiteBlock(),
            LiteGQABlock(kv_heads=1),
        ])
        self.ln_f = RMSNorm(N_EMBD)
        self.head = nn.Linear(N_EMBD, vocab_size, bias=False)

    def forward(self, idx):
        x = self.tok_emb(idx)
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln_f(x))


class TinyConvTitans(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.tok_emb = nn.Embedding(vocab_size, N_EMBD)
        self.blocks = nn.ModuleList([
            GatedShortConvBlock(),
            GatedShortConvBlock(),
            GatedShortConvBlock(),
            TitansLiteBlock(),
        ])
        self.ln_f = RMSNorm(N_EMBD)
        self.head = nn.Linear(N_EMBD, vocab_size, bias=False)

    def forward(self, idx):
        x = self.tok_emb(idx)
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln_f(x))


class TinyMambaAttentionHybrid(nn.Module):
    """Sequential hybrid: local selective state, global attention, local selective state."""

    def __init__(self, vocab_size):
        super().__init__()
        self.tok_emb = nn.Embedding(vocab_size, N_EMBD)
        self.blocks = nn.ModuleList([
            MambaLiteBlock(),
            ModernTransformerBlock(),
            MambaLiteBlock(),
        ])
        self.ln_f = RMSNorm(N_EMBD)
        self.head = nn.Linear(N_EMBD, vocab_size, bias=False)

    def forward(self, idx):
        x = self.tok_emb(idx)
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln_f(x))


class TinyHybridStack(nn.Module):
    def __init__(self, vocab_size, order):
        super().__init__()
        self.tok_emb = nn.Embedding(vocab_size, N_EMBD)
        blocks = []
        for kind in order:
            blocks.append(MambaLiteBlock() if kind == "m" else ModernTransformerBlock())
        self.blocks = nn.ModuleList(blocks)
        self.ln_f = RMSNorm(N_EMBD)
        self.head = nn.Linear(N_EMBD, vocab_size, bias=False)

    def forward(self, idx):
        x = self.tok_emb(idx)
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln_f(x))


class GatedHybridBlock(nn.Module):
    """Experimental input-dependent mixture of a Mamba-like branch and attention branch."""

    def __init__(self):
        super().__init__()
        self.mamba = MambaLiteBlock()
        self.attn = ModernTransformerBlock()
        self.gate = nn.Linear(N_EMBD, N_EMBD)

    def forward(self, x):
        mamba_delta = self.mamba(x) - x
        attn_delta = self.attn(x) - x
        gate = torch.sigmoid(self.gate(x))
        return x + gate * mamba_delta + (1.0 - gate) * attn_delta


class TinyGatedHybrid(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.tok_emb = nn.Embedding(vocab_size, N_EMBD)
        self.blocks = nn.ModuleList([GatedHybridBlock() for _ in range(2)])
        self.ln_f = RMSNorm(N_EMBD)
        self.head = nn.Linear(N_EMBD, vocab_size, bias=False)

    def forward(self, idx):
        x = self.tok_emb(idx)
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln_f(x))


class TinyGatedHybrid1Layer(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.tok_emb = nn.Embedding(vocab_size, N_EMBD)
        self.blocks = nn.ModuleList([GatedHybridBlock()])
        self.ln_f = RMSNorm(N_EMBD)
        self.head = nn.Linear(N_EMBD, vocab_size, bias=False)

    def forward(self, idx):
        x = self.tok_emb(idx)
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln_f(x))


@torch.no_grad()
def evaluate(model, train, val):
    model.eval()
    result = {}
    for name, data in [("train", train), ("val", val)]:
        losses = []
        for _ in range(EVAL_ITERS):
            x, y = get_batch(data)
            logits = model(x)
            loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1))
            losses.append(loss.item())
        result[name] = float(np.mean(losses))
    model.train()
    return result


@torch.no_grad()
def sample(model, meta, max_new_tokens=180):
    model.eval()
    idx = torch.zeros((1, 1), dtype=torch.long, device=DEVICE)
    for _ in range(max_new_tokens):
        logits = model(idx[:, -BLOCK_SIZE:])
        probs = F.softmax(logits[:, -1, :], dim=-1)
        next_idx = torch.multinomial(probs, num_samples=1)
        idx = torch.cat([idx, next_idx], dim=1)
    model.train()
    return "".join(meta["itos"][i] for i in idx[0, 1:].tolist())


def count_params(model):
    return sum(p.numel() for p in model.parameters())


def train_model(name, cls, train, val, meta):
    torch.manual_seed(SEED)
    model = cls(meta["vocab_size"]).to(DEVICE)
    opt = torch.optim.AdamW(model.parameters(), lr=LR)
    start = time.time()
    final_train_loss = None
    for it in range(MAX_ITERS + 1):
        x, y = get_batch(train)
        logits = model(x)
        loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1))
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        final_train_loss = loss.item()
    elapsed = time.time() - start
    scores = evaluate(model, train, val)
    if os.environ.get("SAVE_CHECKPOINT"):
        torch.save(
            {"arch": name, "model_state": model.state_dict(), "meta": meta, "val_loss": scores["val"]},
            ROOT / f"{name}_seed{SEED}.pt",
        )
    return {
        "name": name,
        "params": count_params(model),
        "final_batch_loss": final_train_loss,
        "train_loss": scores["train"],
        "val_loss": scores["val"],
        "elapsed_sec": elapsed,
        "sec_per_iter": elapsed / (MAX_ITERS + 1),
        "sample": sample(model, meta),
    }


def main():
    train, val, meta = load_data()
    models = [
        ("transformer", TinyTransformer),
        ("modern_transformer", TinyModernTransformer),
        ("mamba_lite", TinyMambaLite),
        ("hyena_lite", TinyHyenaLite),
        ("mamba_attention_hybrid", TinyMambaAttentionHybrid),
        ("gated_hybrid_experiment", TinyGatedHybrid),
        ("gated_hybrid_1layer", TinyGatedHybrid1Layer),
        ("hybrid_attention_first", lambda vocab_size: TinyHybridStack(vocab_size, "amm")),
        ("hybrid_attention_last", lambda vocab_size: TinyHybridStack(vocab_size, "mma")),
        ("lfm_conv_only", TinyLFMConvOnly),
        ("lfm_hybrid_middle", lambda vocab_size: TinyLFMHybrid(vocab_size, attention_pos=1)),
        ("lfm_hybrid_last", lambda vocab_size: TinyLFMHybrid(vocab_size, attention_pos=2)),
        ("multiscale_conv_experiment", TinyMultiScaleConv),
        ("lfm_conv_k8", lambda vocab_size: TinyLFMConvOnly(vocab_size, kernel_size=8)),
        ("lfm_conv_k15", lambda vocab_size: TinyLFMConvOnly(vocab_size, kernel_size=15)),
        ("lfm_conv_wavenet", TinyLFMConvWaveNet),
        ("lfm_conv_lite_gqa", TinyLFMLiteGQAHybrid),
        ("lfm_conv3_lite_gqa", TinyLFMConv3LiteGQAHybrid),
        ("lfm_conv3_lite_attn2", lambda vocab_size: TinyLFMConv3LiteGQAHybrid(vocab_size, n_head=2)),
        ("lfm_conv3_lite_attn1", lambda vocab_size: TinyLFMConv3LiteGQAHybrid(vocab_size, n_head=1)),
        ("lfm_conv3k3_lite_gqa", lambda vocab_size: TinyLFMConv3LiteGQAHybrid(vocab_size, kernel_size=3)),
        ("lfm_conv3k8_lite_gqa", lambda vocab_size: TinyLFMConv3LiteGQAHybrid(vocab_size, kernel_size=8)),
        ("conv3_titans_lite_gqa", TinyConvGqaTitans),
        ("conv3_titans_only", TinyConvTitans),
        ("conv3_next_memory_lite_gqa", TinyConvGqaNextMemory),
        ("conv3_next_memory16_lite_gqa", lambda vocab_size: TinyConvGqaNextMemory(vocab_size, memory_dim=16)),
        ("conv3_next_memory64_lite_gqa", lambda vocab_size: TinyConvGqaNextMemory(vocab_size, memory_dim=64)),
        ("conv3_next_memory_only", TinyConvNextMemory),
    ]
    selected = os.environ.get("MODELS")
    if selected:
        wanted = set(selected.split(","))
        models = [(name, cls) for name, cls in models if name in wanted]
    results = []
    for name, cls in models:
        print(f"training {name}...", flush=True)
        result = train_model(name, cls, train, val, meta)
        results.append(result)
        print(json.dumps({k: v for k, v in result.items() if k != "sample"}, indent=2), flush=True)
    output = {
        "config": {
            "block_size": BLOCK_SIZE,
            "batch_size": BATCH_SIZE,
            "n_layer": N_LAYER,
            "n_embd": N_EMBD,
            "n_head": N_HEAD,
            "max_iters": MAX_ITERS,
            "lr": LR,
            "device": DEVICE,
            "seed": SEED,
        },
        "results": results,
    }
    RESULT_PATH.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {RESULT_PATH}")


if __name__ == "__main__":
    main()
