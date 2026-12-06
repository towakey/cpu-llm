import importlib.util
import json
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent
RESULT = ROOT / "results" / "test_rewrite_cache_surgery.json"
spec = importlib.util.spec_from_file_location("srv", ROOT / "memory_server.py")
srv = importlib.util.module_from_spec(spec)
sys.modules["srv"] = srv
spec.loader.exec_module(srv)

EVENTS = ["昨日音楽を聞きました", "今日音楽を録音しました", "今朝音楽を編集しました"]
EXPECTED = "\n".join(EVENTS) + "。"
PROMPT = "ユーザー: 音楽の経験は？\n応答: "


def write(events):
    srv.memory_state = srv.update_memory(
        srv.encode(srv.canonical_event_text("音楽", events)), srv.memory_state, semantic_update=False, copy_write_force=True
    )


def recall():
    actual, _, tokens = srv.generate(PROMPT, max_tokens=120, temperature=0.0, memory_text="")
    return {"actual": actual, "exact": actual == EXPECTED, "completion_tokens": tokens}


def drop_first_cache_entry():
    mem_c = srv.memory_state[0][1]
    keys, values, valid, cache_ids, access = mem_c
    keys = keys[:, 1:]
    values = values[:, 1:]
    valid = valid[:, 1:]
    cache_ids = cache_ids[:, 1:]
    access = access[:, 1:]
    srv.memory_state = ((srv.memory_state[0][0], (keys, values, valid, cache_ids, access)), srv.memory_state[1])


srv.memory_state = None
for count in (1, 2, 3):
    write(EVENTS[:count])
before = recall()
mem_c = srv.memory_state[0][1]
cache_summary = {
    "entries": int(mem_c[3].shape[1]),
    "first_tokens": [srv.decode([token]) for token in mem_c[3][0, :5].tolist()],
    "valid": mem_c[2][0].tolist(),
    "access": mem_c[4][0].tolist(),
    "value_norms_first5": [round(float(x), 4) for x in mem_c[1][0, :5].norm(dim=-1).tolist()],
    "tokens_24_33": [[i, srv.decode([int(mem_c[3][0, i].item())]), bool(mem_c[2][0, i].item())] for i in range(24, min(34, mem_c[3].shape[1]))],
}
if mem_c[3][0, 0].item() == srv.stoi["\n"]:
    drop_first_cache_entry()
    after_drop_newline = recall()
else:
    after_drop_newline = {"skipped": True}
result = {"expected": EXPECTED, "before": before, "cache_summary": cache_summary, "after_drop_newline": after_drop_newline}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
