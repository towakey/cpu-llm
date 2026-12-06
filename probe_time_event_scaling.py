# compare plain vs sentence-chained serialization as time-ordered event count grows
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/time_event_scaling_probe.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_time_scaling_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_time_scaling_knowledge.json")
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "test_time_scaling_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_time_scaling_log.jsonl")
sys.path.insert(0, str(ROOT))
import memory_server as srv

PAIRS = [("映画", "見"), ("寿司", "食べ"), ("本", "読み"), ("音楽", "聞き"), ("散歩", "し"), ("資料", "作り"), ("写真", "撮影し"), ("メモ", "整理し"), ("車", "運転し"), ("花", "育て")]

def make_events(count):
    return ["昨日" + PAIRS[i % len(PAIRS)][0] + "を" + PAIRS[i % len(PAIRS)][1] + "ました" for i in range(count)]

def plain_answer(events):
    stripped = events[:1] + [event[len("昨日"):] for event in events[1:]]
    return "、".join(stripped) + "。"

def chained_answer(events):
    stripped = events[:1] + [event[len("昨日"):] for event in events[1:]]
    return stripped[0] + "。" + "".join("次に" + event + "。" for event in stripped[1:])


def newline_answer(events):
    stripped = events[:1] + [event[len("昨日"):] for event in events[1:]]
    return "\n".join(stripped) + "。"

def run(events, answer):
    text = "ユーザー: 昨日何をした？\n応答: " + answer + "◆\n"
    srv.memory_state = srv.update_memory(srv.encode(text), None)
    started = time.perf_counter()
    actual, _, completion_tokens = srv.generate("ユーザー: 昨日何をした？\n応答: ", max_tokens=len(events) * 25 + 60, temperature=0.0, memory_text="")
    return {
        "exact": actual == answer,
        "chars": len(answer),
        "completion_tokens": completion_tokens,
        "latency_s": round(time.perf_counter() - started, 4),
        "actual": "" if actual == answer else actual,
    }

results = {}
for count in (1, 2, 3, 5, 10, 20):
    events = make_events(count)
    results[str(count)] = {
        "plain": run(events, plain_answer(events)),
        "chained": run(events, chained_answer(events)),
        "newline": run(events, newline_answer(events)),
    }
RESULT.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({count: {kind: row["exact"] for kind, row in rows.items()} for count, rows in results.items()}, ensure_ascii=False))
