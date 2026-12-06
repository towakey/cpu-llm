# measure how cumulative event answers scale in copy cache without HTTP/noise confounds
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/event_scaling.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_event_scaling_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_event_scaling_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "test_event_scaling_knowledge_importance.json")
Path(os.environ["IMPORTANCE_PATH"]).unlink(missing_ok=True)
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "test_event_scaling_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_event_scaling_log.jsonl")
Path(os.environ["MEMORY_PATH"]).unlink(missing_ok=True)

sys.path.insert(0, str(ROOT))
import memory_server as srv

TIMES = ["昨日", "今日", "今朝", "さっき", "先週", "先月", "去年"]
ACTIONS = ["見", "撮影し", "編集し", "評価し", "共有し", "選び", "予約し", "購入し", "再生し", "保存し"]

def make_events(count):
    return [TIMES[i % len(TIMES)] + "映画を" + ACTIONS[i % len(ACTIONS)] + "ました" for i in range(count)]

def expected_answer(events):
    return "、".join(events) + "。"

def uncapped_event_text(topic, events):
    answer = "、".join(events) + "。"
    return f"ユーザー: {topic}の経験は？" + chr(10) + f"応答: {answer}◆" + chr(10)


def run(count):
    events = make_events(count)
    text = uncapped_event_text("映画", events)
    srv.memory_state = srv.update_memory(srv.encode(text), None)
    started = time.perf_counter()
    actual, prompt_tokens, completion_tokens = srv.generate(
        "ユーザー: 映画の経験は？\n応答: ", max_tokens=count * 25 + 50, temperature=0.0, memory_text=""
    )
    latency = time.perf_counter() - started
    expected = expected_answer(events)
    return {
        "count": count,
        "exact": actual == expected,
        "expected_chars": len(expected),
        "actual_chars": len(actual),
        "completion_tokens": completion_tokens,
        "latency_s": round(latency, 4),
        "actual": actual if actual != expected else "",
    }

results = [run(count) for count in (1, 2, 3, 5, 10, 20, 40, 80, 160)]
summary = {"results": results, "max_exact_count": max((row["count"] for row in results if row["exact"]), default=0)}
RESULT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False))
