import json
import os
import tempfile
import time
import statistics
from pathlib import Path

import torch
import torch.nn.functional as F


def bench(fn, repeat=80):
    for _ in range(10):
        fn()
    times = []
    for _ in range(repeat):
        start = time.perf_counter()
        fn()
        times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times)


class ExportableReadModel(torch.nn.Module):
    """Tensor-only continuous read path for the current memory-last checkpoint.

    This is a feasibility probe, not the production path: episode/direct/chain control
    is intentionally absent and must stay in Python.
    """

    def __init__(self, base):
        super().__init__()
        self.base = base
        self.memory_block = base.blocks[-1]
        assert base.memory_after_attention
        assert self.memory_block.sparse_key and self.memory_block.hidden_key and self.memory_block.split_key_score
        assert not self.memory_block.multiscale_key and not self.memory_block.hybrid_key and not self.memory_block.context_key

    def forward(self, idx, mem_s, keys, values, valid):
        base = self.base
        mb = self.memory_block
        token_input = base.tok_emb(idx)
        x = token_input
        for block in base.blocks[:-1]:
            x = block(x)

        residual = x[:, -1:]
        z_full = mb.ln(x)
        z = z_full[:, -1:]
        sq = F.normalize(mb.sq_proj(z), dim=-1)
        hidden_context = F.normalize(mb.cz_key_proj(z), dim=-1)
        context_beta = torch.sigmoid(mb.context_beta_proj(z)).squeeze(-1) * mb.hidden_beta_scale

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

        batch, seq_len, _ = z.shape
        out_s = torch.bmm(sq, mem_s.transpose(1, 2))
        null_key = F.normalize(mb.copy_null_key, dim=0).view(1, 1, -1).expand(batch, 1, -1)
        hidden_dim = mb.hidden_key_dim
        hidden = torch.bmm(cq[..., :hidden_dim], null_key[..., :hidden_dim].transpose(1, 2))
        sparse_score = torch.bmm(cq[..., hidden_dim:], null_key[..., hidden_dim:].transpose(1, 2))
        null_scores = sparse_score + context_beta.unsqueeze(-1) * hidden
        entry_hidden = torch.bmm(cq[..., :hidden_dim], keys[..., :hidden_dim].transpose(1, 2))
        entry_sparse = torch.bmm(cq[..., hidden_dim:], keys[..., hidden_dim:].transpose(1, 2))
        entry_scores = entry_sparse + context_beta.unsqueeze(-1) * entry_hidden
        entry_scores = entry_scores.masked_fill(~valid.unsqueeze(1), -1e4)
        scores = torch.cat([null_scores, entry_scores], dim=-1) * torch.exp(mb.copy_cache_logit_scale)
        weights = F.softmax(scores, dim=-1)
        out_c = torch.bmm(weights[:, :, 1:], values)
        copy_confidence = weights[:, :, 1:].max(dim=-1).values
        out_s = out_s * (1.0 - copy_confidence).unsqueeze(-1)
        y = torch.cat([out_s, out_c * mb.copy_output_scale], dim=-1)
        x = residual + mb.out_proj(y)
        x = x + mb.mlp(mb.ln_mlp(x))
        return base.head(base.ln_f(x))


def main():
    root = Path(__file__).resolve().parent
    result = {}
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        os.environ["MEMORY_PATH"] = str(tmp / "memory.pt")
        os.environ["KNOWLEDGE_PATH"] = str(tmp / "knowledge.json")
        os.environ["EXPERIENCE_INDEX_PATH"] = str(tmp / "experience_index.json")
        os.environ["IMPORTANCE_PATH"] = str(tmp / "importance.json")
        os.environ["EXPERIENCE_PATH"] = str(tmp / "experience.jsonl")
        import memory_server as srv

        srv.model.incremental_decode = False
        srv.model.requires_grad_(False)
        for block in srv.model.blocks:
            if hasattr(block, "copy_chain_boost"):
                block.chain_prev_batched = None
                block.copy_episode_bias = None
                block.copy_direct_last = None
                block.copy_require_episode_match = False
                block.copy_direct_boost = 0
                block.copy_chain_boost = 0

        exportable = ExportableReadModel(srv.model).eval()
        episodes = [
            "ユーザー: 好きな果物は？\n応答: りんごです。◆",
            "ユーザー: 好きな色は？\n応答: 青です。◆",
        ]
        state = None
        states = []
        for episode in episodes:
            state = srv.update_memory(srv.encode(episode), state)
            states.append((episode, state))

        comparisons = []
        for label, state in states:
            mem_s, (keys, values, valid, token_ids, access) = state[0]
            for text in ("ユーザー: 好きな果物は？\n応答: ", "ユーザー: 未知未知未知？\n応答: "):
                x = torch.tensor([srv.encode(text)], dtype=torch.long)
                with torch.no_grad():
                    expected = srv.model(x, memory_state=state, update_memory=False, last_only=True).numpy()
                    actual = exportable(x, mem_s, keys, values, valid).numpy()
                comparisons.append({
                    "state": label,
                    "case": "matched" if "果物" in text else "unknown",
                    "entries": int(keys.size(1)),
                    "max_diff": float((expected - actual).__abs__().max()),
                    "argmax_same": bool(expected[0, -1].argmax() == actual[0, -1].argmax()),
                })
        result["eager_tensor_read_comparison"] = comparisons

        try:
            import onnxruntime as ort
        except Exception as exc:
            result["onnxruntime_import"] = type(exc).__name__ + ": " + str(exc).splitlines()[0]
        else:
            result["onnxruntime_import"] = "ok"
            mem_s, (keys, values, valid, token_ids, access) = state[0]
            probe_x = torch.tensor([srv.encode("ユーザー: 好きな果物は？\n応答: ")], dtype=torch.long)
            onnx_path = tmp / "exportable_read.onnx"
            with torch.inference_mode():
                torch.onnx.export(
                    exportable,
                    (probe_x, mem_s, keys, values, valid),
                    str(onnx_path),
                    input_names=["idx", "mem_s", "keys", "values", "valid"],
                    output_names=["logits"],
                    opset_version=17,
                    dynamic_axes={
                        "idx": {1: "seq"},
                        "keys": {1: "entries"},
                        "values": {1: "entries"},
                        "valid": {1: "entries"},
                    },
                )
            session = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
            onnx_rows = []
            for label, state in states:
                mem_s, (keys, values, valid, token_ids, access) = state[0]
                for text in ("ユーザー: 好きな果物は？\n応答: ", "ユーザー: 未知未知未知？\n応答: "):
                    x = torch.tensor([srv.encode(text)], dtype=torch.long)
                    with torch.no_grad():
                        expected = exportable(x, mem_s, keys, values, valid).numpy()
                    feed = {"idx": x.numpy(), "mem_s": mem_s.numpy(), "keys": keys.numpy(), "values": values.numpy(), "valid": valid.numpy()}
                    actual = session.run(None, feed)[0]
                    onnx_rows.append({
                        "state": label,
                        "case": "matched" if "果物" in text else "unknown",
                        "entries": int(keys.size(1)),
                        "max_diff": float((expected - actual).__abs__().max()),
                        "argmax_same": bool(expected[0, -1].argmax() == actual[0, -1].argmax()),
                    })
            result["onnx_tensor_read_comparison"] = onnx_rows
            result["onnx_inputs"] = [item.name for item in session.get_inputs()]
            eager_ms = bench(lambda: exportable(probe_x, mem_s, keys, values, valid))
            onnx_ms = bench(lambda: session.run(None, {"idx": probe_x.numpy(), "mem_s": mem_s.numpy(), "keys": keys.numpy(), "values": values.numpy(), "valid": valid.numpy()}))
            result["benchmark"] = {"entries": int(keys.size(1)), "eager_ms": eager_ms, "onnx_ms": onnx_ms, "speedup": eager_ms / onnx_ms}

    out = root / "results" / "exportable_memory_read_probe.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
