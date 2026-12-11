"""A/B validation: ONNX hybrid inference must replicate eager generation semantics."""
import os
import tempfile
from pathlib import Path

import torch

_tmp = Path(tempfile.mkdtemp())
os.environ["MEMORY_PATH"] = str(_tmp / "memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(_tmp / "knowledge.json")
os.environ["EXPERIENCE_INDEX_PATH"] = str(_tmp / "experience_index.json")
os.environ["IMPORTANCE_PATH"] = str(_tmp / "importance.json")
os.environ["EXPERIENCE_PATH"] = str(_tmp / "experience.jsonl")

import memory_server as srv

failures = []


def check(name, condition, detail=""):
    if condition:
        print(f"PASS {name}")
    else:
        print(f"FAIL {name} {detail}")
        failures.append(name)


def fresh_state():
    srv.memory_state = None
    for block in srv.model.blocks:
        if hasattr(block, "chain_prev_batched"):
            block.chain_prev_batched = None
    srv.model.decode_cache = None


def generate_both(prompt, max_tokens=40):
    """Run eager then ONNX generation on identical state; restore state in between."""
    saved = (srv.clone_part(srv.memory_state[0]), srv.clone_part(srv.memory_state[1])) if srv.memory_state is not None else None
    os.environ["ONNX_INFERENCE"] = "0"
    srv.onnx_driver = None
    for block in srv.model.blocks:
        if hasattr(block, "chain_prev_batched"):
            block.chain_prev_batched = None
    srv.model.decode_cache = None
    eager_out = srv.generate(prompt, max_tokens=max_tokens, temperature=0.0, memory_text="")
    if saved is not None:
        srv.memory_state = (srv.clone_part(saved[0]), srv.clone_part(saved[1]))
    os.environ["ONNX_INFERENCE"] = "1"
    srv.onnx_driver = "uninitialized"
    for block in srv.model.blocks:
        if hasattr(block, "chain_prev_batched"):
            block.chain_prev_batched = None
    srv.model.decode_cache = None
    onnx_out = srv.generate(prompt, max_tokens=max_tokens, temperature=0.0, memory_text="")
    driver_engaged = srv.get_onnx_driver() is not None
    os.environ["ONNX_INFERENCE"] = "0"
    srv.onnx_driver = "uninitialized"
    if not driver_engaged:
        raise RuntimeError("ONNX driver failed to build; test would compare eager against itself")
    return eager_out, onnx_out


# seed memory with facts and events through real writes
fresh_state()
srv.generate("ユーザー: 好きな果物は？\n応答: ", max_tokens=20, temperature=0.0, memory_text="ユーザー: 好きな果物は？\n応答: りんごです。")
srv.generate("ユーザー: 好きな色は？\n応答: ", max_tokens=20, temperature=0.0, memory_text="ユーザー: 好きな色は？\n応答: 青です。")
srv.generate("ユーザー: 昨日何をした？\n応答: ", max_tokens=20, temperature=0.0, memory_text="ユーザー: 昨日何をした？\n応答: 映画を見ました。")

# 1. exact matched query: chain bypass dominates, outputs must be identical
eager, onnx = generate_both("ユーザー: 好きな果物は？\n応答: ")
check("exact_match_fact", eager[0] == onnx[0], f"eager={eager[0]!r} onnx={onnx[0]!r}")
check("exact_match_fact_content", "りんご" in onnx[0], onnx[0])

# 2. unknown query: force-null path, freeform generation
eager, onnx = generate_both("ユーザー: 未知未知未知？\n応答: ")
check("unknown_force_null_exact", eager[0] == onnx[0], f"eager={eager[0]!r} onnx={onnx[0]!r}")

# 3. second fact exact match
eager, onnx = generate_both("ユーザー: 好きな色は？\n応答: ")
check("second_fact", eager[0] == onnx[0], f"eager={eager[0]!r} onnx={onnx[0]!r}")
check("second_fact_content", "青" in onnx[0], onnx[0])

# 4. event memory query
eager, onnx = generate_both("ユーザー: 昨日何をした？\n応答: ")
check("event_query", eager[0] == onnx[0], f"eager={eager[0]!r} onnx={onnx[0]!r}")

# 5. empty-memory freeform (no entries at all)
fresh_state()
eager, onnx = generate_both("ユーザー: こんにちは\n応答: ")
check("empty_memory_freeform", eager[0] == onnx[0], f"eager={eager[0]!r} onnx={onnx[0]!r}")

print("FAILURES:", failures if failures else "none")
raise SystemExit(1 if failures else 0)
