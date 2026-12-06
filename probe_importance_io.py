# measure JSON write cost split between knowledge facts and importance metadata
import json
import time
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / "results/importance_io.json"
WRITE_PATH = ROOT / "results" / "test_importance_io.json"


def write_json(obj):
    WRITE_PATH.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def measure(obj, writes=30):
    write_json(obj)
    start = time.perf_counter()
    for _ in range(writes):
        write_json(obj)
    return (time.perf_counter() - start) * 1000 / writes, WRITE_PATH.stat().st_size


results = {}
for count in (100, 1000, 10000):
    knowledge = {
        f"topic{i}": [f"これはtopic{i}に関する長めのfact aspectです。", f"さらにtopic{i}の補足aspectです。"]
        for i in range(count)
    }
    importance = {
        f"fact:topic{i}": {"score": 1.0, "date": "2026-12-01"}
        for i in range(count)
    }
    knowledge_ms, knowledge_bytes = measure(knowledge)
    importance_ms, importance_bytes = measure(importance)
    results[str(count)] = {
        "knowledge_ms_per_write": round(knowledge_ms, 3),
        "importance_ms_per_write": round(importance_ms, 3),
        "knowledge_bytes": knowledge_bytes,
        "importance_bytes": importance_bytes,
        "time_ratio": round(knowledge_ms / importance_ms, 2) if importance_ms else None,
    }

WRITE_PATH.unlink(missing_ok=True)
RESULT.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(results, ensure_ascii=False))
