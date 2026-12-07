# measure compressed same-action topic-event answers as event count grows
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/topic_event_compression_probe.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "topic_compression_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "topic_compression_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "topic_compression_importance.json")
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "topic_compression_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "topic_compression_log.jsonl")
sys.path.insert(0, str(ROOT))
import memory_server as srv

rows = []
for count in (6, 10, 20, 40):
    events = [f"{index}日前映画を見ました" for index in range(count, 0, -1)]
    answer = "\n".join(srv.compressed_event_phrases("映画", events)) + "。"
    text = "ユーザー: 映画の経験は？\n応答: " + answer + "◆\n"
    state = srv.update_memory(srv.encode(text), None, semantic_update=False, copy_write_force=True)
    srv.memory_state = (srv.clone_part(state[0]), srv.clone_part(state[1]))
    started = time.perf_counter()
    actual, _, completion_tokens = srv.generate("ユーザー: 映画の経験は？\n応答: ", temperature=0.0, max_tokens=500)
    latency = time.perf_counter() - started
    rows.append({
        "events": count,
        "canonical_tokens": len(srv.encode(text)),
        "answer_chars": len(answer),
        "completion_tokens": completion_tokens,
        "latency_s": round(latency, 4),
        "exact": actual == answer,
        "answer_prefix": answer[:120],
    })
    srv.memory_state = None

payload = {"results": rows, "token_budget": srv.MAX_EVENT_ANSWER_TOKENS}
RESULT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(payload, ensure_ascii=False))
