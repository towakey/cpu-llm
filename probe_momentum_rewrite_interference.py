# test whether stale momentum causes rewrite interference after copy-cache compaction
import json
import os
import sys
import torch
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/momentum_rewrite_interference.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_topic_newline_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_topic_newline_knowledge.json")
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "test_topic_newline_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_topic_newline_log.jsonl")
sys.path.insert(0, str(ROOT))
import memory_server as srv

EXPECTED = "昨日音楽を聞きました\n今日音楽を録音しました\n今朝音楽を編集しました。"
PROMPT = "ユーザー: 音楽の経験は？\n応答: "
saved = (srv.clone_part(srv.memory_state[0]), srv.clone_part(srv.memory_state[1]))
actual, _, _ = srv.generate(PROMPT, max_tokens=120, temperature=0.0, memory_text="")
srv.memory_state = (srv.clone_part(saved[0]), srv.clone_part(saved[1]))
momentum = srv.memory_state[1]
srv.memory_state = (srv.memory_state[0], (torch.zeros_like(momentum[0]), momentum[1]))
zeroed, _, _ = srv.generate(PROMPT, max_tokens=120, temperature=0.0, memory_text="")
srv.memory_state = (srv.clone_part(saved[0]), srv.clone_part(saved[1]))
memory = srv.memory_state[0]
srv.memory_state = ((torch.zeros_like(memory[0]), memory[1]), srv.memory_state[1])
zero_fast, _, _ = srv.generate(PROMPT, max_tokens=120, temperature=0.0, memory_text="")
result = {"expected": EXPECTED, "original": {"actual": actual, "exact": actual == EXPECTED}, "zero_momentum": {"actual": zeroed, "exact": zeroed == EXPECTED}, "zero_fast_memory": {"actual": zero_fast, "exact": zero_fast == EXPECTED}}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
