import json
import os
import statistics
import tempfile
import time
from pathlib import Path

import torch


def bench(fn, repeat=80):
    for _ in range(10):
        fn()
    times = []
    for _ in range(repeat):
        start = time.perf_counter()
        fn()
        times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times)


def main():
    root = Path(__file__).resolve().parent
    out_path = root / "results" / "inference_compilation_probe.json"
    result = {"torch": torch.__version__}

    try:
        linear = torch.nn.Linear(8, 8)
        compiled = torch.compile(linear)
        compiled(torch.randn(1, 8))
        result["torch_compile_simple"] = "ok"
    except Exception as exc:
        result["torch_compile_simple"] = type(exc).__name__ + ": " + str(exc).splitlines()[0]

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

        class StaticExportWrapper(torch.nn.Module):
            def forward(self, idx):
                return srv.model(idx, memory_state=None, update_memory=False, last_only=True)

        wrapped = StaticExportWrapper().eval()
        try:
            import onnxruntime as ort
        except Exception as exc:
            result["onnxruntime_import"] = type(exc).__name__ + ": " + str(exc).splitlines()[0]
        else:
            result["onnxruntime_import"] = "ok"
            onnx_path = tmp / "model_dynamic.onnx"
            probe = torch.randint(0, srv.meta["vocab_size"], (1, 8))
            with torch.inference_mode():
                torch.onnx.export(
                    wrapped,
                    probe,
                    str(onnx_path),
                    input_names=["idx"],
                    output_names=["logits"],
                    opset_version=17,
                    dynamic_axes={"idx": {1: "seq"}, "logits": {1: "seq"}},
                )
            session = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
            rows = []
            for length in (8, 16, 64):
                torch.manual_seed(length)
                x = torch.randint(0, srv.meta["vocab_size"], (1, length))
                xn = x.numpy()
                with torch.no_grad():
                    expected = wrapped(x).numpy()
                actual = session.run(None, {"idx": xn})[0]
                eager_ms = bench(lambda: wrapped(x))
                onnx_ms = bench(lambda: session.run(None, {"idx": xn}))
                rows.append({
                    "length": length,
                    "max_diff": float((expected - actual).__abs__().max()),
                    "argmax_same": bool(expected[0, -1].argmax() == actual[0, -1].argmax()),
                    "eager_ms": eager_ms,
                    "onnx_ms": onnx_ms,
                    "speedup": eager_ms / onnx_ms,
                })
            result["static_empty_memory_proxy"] = rows

            state = srv.update_memory(srv.encode("ユーザー: 好きな果物は？\n応答: りんごです。◆"), None)
            mem_s, (keys, values, valid, token_ids, access) = state[0]
            mom_s, mom_access = state[1]

            class StatefulExportWrapper(torch.nn.Module):
                def forward(self, idx, mem_s, keys, values, valid, token_ids, access, mom_s, mom_access):
                    memory = (mem_s, (keys, values, valid, token_ids, access))
                    momentum = (mom_s, mom_access)
                    return srv.model(idx, memory_state=(memory, momentum), update_memory=False, last_only=True)

            def encoded_batch(text):
                return torch.tensor([srv.encode(text)], dtype=torch.long)

            def export_stateful(path):
                wrapped_state = StatefulExportWrapper().eval()
                probe_state = encoded_batch("ユーザー: 好きな果物は？" + chr(10) + "応答: ")
                with torch.inference_mode():
                    torch.onnx.export(
                        wrapped_state,
                        (probe_state, mem_s, keys, values, valid, token_ids, access, mom_s, mom_access),
                        str(path),
                        input_names=["idx", "mem_s", "keys", "values", "valid", "token_ids", "access", "mom_s", "mom_access"],
                        output_names=["logits"],
                        opset_version=17,
                        dynamic_axes={"idx": {1: "seq"}},
                    )
                return wrapped_state

            def reset_copy_control():
                for block in srv.model.blocks:
                    if hasattr(block, "copy_chain_boost"):
                        block.chain_prev_batched = None
                        block.copy_episode_bias = None
                        block.copy_direct_last = None
                        block.copy_require_episode_match = False

            def compare_stateful(wrapped_state, onnx_file):
                session_state = ort.InferenceSession(str(onnx_file), providers=["CPUExecutionProvider"])
                rows = []
                cases = (
                    ("matched_query", "ユーザー: 好きな果物は？" + chr(10) + "応答: "),
                    ("matched_prefix", "ユーザー: 好きな果物は？" + chr(10) + "応答: り"),
                    ("unknown_query", "ユーザー: 未知未知未知？" + chr(10) + "応答: "),
                )
                for label, text in cases:
                    x = encoded_batch(text)
                    reset_copy_control()
                    with torch.no_grad():
                        expected = wrapped_state(x, mem_s, keys, values, valid, token_ids, access, mom_s, mom_access).numpy()
                    direct = None
                    for block in srv.model.blocks:
                        if hasattr(block, "copy_direct_last"):
                            direct = block.copy_direct_last
                    feed = {"idx": x.numpy(), "mem_s": mem_s.numpy(), "keys": keys.numpy(), "values": values.numpy()}
                    actual = session_state.run(None, feed)[0]
                    rows.append({
                        "case": label,
                        "max_diff": float((expected - actual).__abs__().max()),
                        "argmax_same": bool(expected[0, -1].argmax() == actual[0, -1].argmax()),
                        "eager_direct_copy": direct is not None,
                    })
                return {
                    "onnx_inputs": [item.name for item in session_state.get_inputs()],
                    "cases": rows,
                }

            reset_copy_control()
            full_state = export_stateful(tmp / "model_stateful.onnx")
            result["stateful_current_control_flow"] = compare_stateful(full_state, tmp / "model_stateful.onnx")

            for block in srv.model.blocks:
                if hasattr(block, "copy_chain_boost"):
                    block.copy_direct_boost = 0
                    block.copy_chain_boost = 0
            tensor_state = export_stateful(tmp / "model_stateful_tensoronly.onnx")
            result["stateful_tensor_only_proxy"] = compare_stateful(tensor_state, tmp / "model_stateful_tensoronly.onnx")
            result["production_scope"] = (
                "static proxy plus diagnostic stateful export only; production use needs Python direct/chain control "
                "externalized and copy-cache dynamic shape/control made tensor-native"
            )

    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
