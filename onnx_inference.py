"""Hybrid ONNX inference: tensor-native continuous read in ONNX, direct/chain control in Python.

The copy cache's direct-copy and chaining logic is data-dependent Python control flow, so it
cannot be exported (research-log #311). This module exports only the continuous memory read
(research-log #312) and replicates the control plane in Python, keeping production semantics.
"""
import hashlib
import os
from pathlib import Path

import torch
import torch.nn.functional as F


class ExportableReadModel(torch.nn.Module):
    """Tensor-only continuous read path with control inputs.

    inputs: idx, mem_s, keys, values, valid, episode_bias, chain_boost, crowd_scale, copy_enabled
    outputs: logits (pre-direct-boost), weights, cq
    """

    def __init__(self, base):
        super().__init__()
        self.base = base
        self.memory_block = base.blocks[-1]
        assert base.memory_after_attention
        mb = self.memory_block
        assert mb.sparse_key and mb.hidden_key and mb.split_key_score
        assert not mb.multiscale_key and not mb.hybrid_key and not mb.context_key

    def forward(self, idx, mem_s, keys, values, valid, episode_bias, chain_boost, crowd_scale, copy_enabled):
        base = self.base
        mb = self.memory_block
        token_input = base.tok_emb(idx)
        x = token_input
        for block in base.blocks[:-1]:
            x = block(x)

        residual = x[:, -1:]
        z = mb.ln(x)[:, -1:]
        sq = F.normalize(mb.sq_proj(z), dim=-1)
        hidden_context = F.normalize(mb.cz_key_proj(z), dim=-1)
        context_beta = torch.sigmoid(mb.context_beta_proj(z)).squeeze(-1) * mb.hidden_beta_scale
        context_beta = context_beta * crowd_scale

        shifted = [idx]
        for _shift in range(2):
            shifted.append(F.pad(shifted[-1][:, :-1], (1, 0), value=mb.sparse_vocab - 1))
        shifted = [ids[:, -1:] for ids in shifted]
        hot = [F.one_hot(ids, num_classes=mb.sparse_vocab).to(z.dtype) for ids in shifted]
        parts = hot[:mb.sparse_order]
        eq1 = (shifted[0] == shifted[1]).unsqueeze(-1).to(z.dtype)
        eq2 = (shifted[0] == shifted[2]).unsqueeze(-1).to(z.dtype)
        parts += [eq1 * mb.repeat_key_scale, (1.0 - eq1) * mb.repeat_key_scale, eq2 * mb.repeat_key_scale, (1.0 - eq2) * mb.repeat_key_scale]
        lengths = [mb.token_length[ids.clamp(max=mb.token_length.numel() - 1)] for ids in shifted]
        long0 = (lengths[0] >= 2).unsqueeze(-1).to(z.dtype)
        long1 = (lengths[1] >= 2).unsqueeze(-1).to(z.dtype)
        parts += [long0 * mb.length_key_scale, (1.0 - long0) * mb.length_key_scale, long1 * mb.length_key_scale, (1.0 - long1) * mb.length_key_scale]
        sparse = torch.cat(parts, dim=-1) / (float(len(parts)) ** 0.5)
        sparse = F.normalize(sparse, dim=-1)
        cq = F.normalize(torch.cat([hidden_context * mb.hidden_key_scale, sparse], dim=-1), dim=-1)

        batch = z.size(0)
        out_s = torch.bmm(sq, mem_s.transpose(1, 2))
        hidden_dim = mb.hidden_key_dim
        null_key = F.normalize(mb.copy_null_key, dim=0).view(1, 1, -1).expand(batch, 1, -1)
        hidden = torch.bmm(cq[..., :hidden_dim], null_key[..., :hidden_dim].transpose(1, 2))
        sparse_score = torch.bmm(cq[..., hidden_dim:], null_key[..., hidden_dim:].transpose(1, 2))
        null_scores = sparse_score + context_beta.unsqueeze(-1) * hidden
        entry_hidden = torch.bmm(cq[..., :hidden_dim], keys[..., :hidden_dim].transpose(1, 2))
        entry_sparse = torch.bmm(cq[..., hidden_dim:], keys[..., hidden_dim:].transpose(1, 2))
        entry_scores = entry_sparse + context_beta.unsqueeze(-1) * entry_hidden
        entry_scores = entry_scores.masked_fill(~valid.unsqueeze(1), -1e4)
        scale = torch.exp(mb.copy_cache_logit_scale)
        # episode/chain bias is added after the logit scale, matching the eager control flow
        null_part = null_scores * scale
        entry_part = entry_scores * scale + episode_bias.view(1, 1, -1) + chain_boost.view(1, 1, -1)
        scores = torch.cat([null_part, entry_part], dim=-1)
        weights = F.softmax(scores, dim=-1)
        out_c = torch.bmm(weights[:, :, 1:], values)
        copy_confidence = weights[:, :, 1:].max(dim=-1).values
        out_c = out_c * copy_enabled
        copy_confidence = copy_confidence * copy_enabled
        out_s = out_s * (1.0 - copy_confidence).unsqueeze(-1)
        y = torch.cat([out_s, out_c * mb.copy_output_scale], dim=-1)
        x = residual + mb.out_proj(y)
        x = x + mb.mlp(mb.ln_mlp(x))
        logits = base.head(base.ln_f(x))
        return logits, weights, cq


def export_key(model):
    root = Path(__file__).resolve().parent
    state = model.state_dict()
    pieces = []
    for name in sorted(state):
        tensor = state[name]
        pieces.append(name.encode() + tensor.cpu().numpy().tobytes()[:4096] + str(tuple(tensor.shape)).encode())
    return hashlib.sha1(b"".join(pieces)).hexdigest()[:16]


def build_session(model, cache_dir=None):
    import onnxruntime as ort

    root = Path(__file__).resolve().parent
    cache_dir = Path(cache_dir) if cache_dir else root / "results" / "onnx_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    onnx_path = cache_dir / f"read_{export_key(model)}.onnx"
    exportable = ExportableReadModel(model).eval()
    if not onnx_path.exists():
        batch, entries = 1, 2
        mb = exportable.memory_block
        idx = torch.zeros((1, 4), dtype=torch.long)
        mem_s = torch.zeros(batch, mb.semantic_dim, mb.semantic_dim)
        keys = torch.zeros(batch, entries, mb.copy_key_dim)
        values = torch.zeros(batch, entries, mb.copy_dim)
        valid = torch.ones(batch, entries, dtype=torch.bool)
        zeros = torch.zeros(entries)
        one = torch.ones(1)
        with torch.inference_mode():
            torch.onnx.export(
                exportable,
                (idx, mem_s, keys, values, valid, zeros.clone(), zeros.clone(), one.clone(), one.clone()),
                str(onnx_path),
                input_names=["idx", "mem_s", "keys", "values", "valid", "episode_bias", "chain_boost", "crowd_scale", "copy_enabled"],
                output_names=["logits", "weights", "cq"],
                opset_version=17,
                dynamic_axes={
                    "idx": {1: "seq"},
                    "keys": {1: "entries"},
                    "values": {1: "entries"},
                    "valid": {1: "entries"},
                    "episode_bias": {0: "entries"},
                    "chain_boost": {0: "entries"},
                },
            )
    return ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"]), exportable


class OnnxCopyDriver:
    """Python control plane replicating EpisodicCacheMemoryBlock read-time control."""

    def __init__(self, model, session):
        self.model = model
        self.session = session
        self.block = model.blocks[-1]
        with torch.no_grad():
            self.token_bank = F.normalize(
                self.block.cv_tok_proj(self.block.copy_token_embedding_weight), dim=-1
            ).numpy()

    def forward_step(self, context_ids, state, episode_bias, require_copy_match):
        block = self.block
        memory, _momentum = state
        mem_s, mem_c = memory
        keys, values, valid, cache_token_ids, access = block.copy_cache_parts(mem_c, 1, mem_s.device)
        n = keys.size(1)
        padded = n == 0
        if padded:
            n = 1
            keys = torch.zeros(1, 1, block.copy_key_dim)
            values = torch.zeros(1, 1, block.copy_dim)
            valid = torch.zeros(1, 1, dtype=torch.bool)
            cache_token_ids = torch.full((1, 1), -1, dtype=torch.long)

        chain_prev = block.chain_prev_batched
        chain_vec = torch.zeros(n)
        if block.copy_chain_boost and chain_prev is not None and not padded:
            nxt = chain_prev + 1
            if 1 <= nxt <= n and bool(valid[0, nxt - 1]):
                boost = block.copy_chain_boost
                if episode_bias is not None and nxt - 1 < episode_bias.numel() and episode_bias[nxt - 1] > 0:
                    boost = boost * block.copy_episode_chain_ratio
                chain_vec[nxt - 1] = boost

        if episode_bias is not None and chain_prev is None and not padded and episode_bias.numel() == n:
            bias_input = episode_bias.detach().clone().float()
        else:
            bias_input = torch.zeros(n)

        force_null = bool(require_copy_match and episode_bias is None)
        copy_enabled = torch.zeros(1) if force_null else torch.ones(1)
        crowd_scale = torch.ones(1)
        if not padded and getattr(block, "crowd_beta", False):
            frac = min(max((n - 64) / float(block.crowd_beta_ramp), 0.0), 1.0)
            crowd_scale = torch.tensor([1.0 + (block.crowd_beta_factor - 1.0) * frac])

        idx = torch.tensor([list(context_ids)], dtype=torch.long)
        feed = {
            "idx": idx.numpy(),
            "mem_s": mem_s.numpy(),
            "keys": keys.numpy(),
            "values": values.numpy(),
            "valid": valid.numpy(),
            "episode_bias": bias_input.numpy(),
            "chain_boost": chain_vec.numpy(),
            "crowd_scale": crowd_scale.numpy().astype("float32"),
            "copy_enabled": copy_enabled.numpy().astype("float32"),
        }
        logits_np, weights_np, cq_np = self.session.run(None, feed)
        logits = torch.from_numpy(logits_np.copy())
        weights = torch.from_numpy(weights_np.copy())
        cq = torch.from_numpy(cq_np.copy())

        has_entries = not padded and weights.size(-1) > 1
        if force_null:
            block.chain_prev_batched = None
        if not force_null and block.copy_chain_boost and has_entries:
            top_w, top_i = weights[0, -1, 1:].max(dim=0)
            block.chain_prev_batched = int(top_i.item()) + 1 if float(top_w.item()) > 0.25 else None

        if not force_null and block.copy_direct_boost and has_entries:
            top_w, top_i = weights[0, -1, 1:].max(dim=0)
            entry = int(top_i.item())
            hidden_dim = block.hidden_key_dim
            query = cq[0, -1]
            key = keys[0, entry]
            hidden_score = float((query[:hidden_dim] @ key[:hidden_dim]).item())
            if float(top_w.item()) >= block.copy_direct_threshold and hidden_score >= block.copy_direct_hidden_min:
                token_id = int(cache_token_ids[0, entry].item())
                if token_id < 0:
                    copied = F.normalize(values[0, entry].unsqueeze(0), dim=-1).numpy()
                    token_id = int((copied @ self.token_bank.T).argmax())
                boost = block.copy_direct_boost
                if token_id in block.copy_direct_byte_token_ids:
                    boost = boost * block.copy_direct_byte_ratio
                logits[0, -1, token_id] = logits[0, -1, token_id] + boost * float(top_w.item())
        return logits
