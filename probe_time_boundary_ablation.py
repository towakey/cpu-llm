# isolate whether sentence boundary or connective stabilizes time-event copy
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/time_boundary_ablation.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_time_boundary_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_time_boundary_knowledge.json")
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "test_time_boundary_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_time_boundary_log.jsonl")
sys.path.insert(0, str(ROOT))
import memory_server as srv

EVENTS = ["昨日映画を見ました", "昨日寿司を食べました", "昨日本を読みました", "昨日音楽を聞きました", "昨日散歩をしました"]
STRIPPED = EVENTS[:1] + [event[len("昨日"):] for event in EVENTS[1:]]
FORMATS = {
    "comma": "、".join(STRIPPED) + "。",
    "period": STRIPPED[0] + "。" + "".join(event + "。" for event in STRIPPED[1:]),
    "comma_next": STRIPPED[0] + "、" + "".join("次に" + event + "、" for event in STRIPPED[1:]).rstrip("、") + "。",
    "period_next": STRIPPED[0] + "。" + "".join("次に" + event + "。" for event in STRIPPED[1:]),
    "newline": "\n".join(STRIPPED) + "。",
}

def run(answer):
    text = "ユーザー: 昨日何をした？\n応答: " + answer + "◆\n"
    srv.memory_state = srv.update_memory(srv.encode(text), None)
    actual, _, tokens = srv.generate("ユーザー: 昨日何をした？\n応答: ", max_tokens=180, temperature=0.0, memory_text="")
    return {"answer": answer, "actual": actual, "exact": actual == answer, "completion_tokens": tokens}

result = {name: run(answer) for name, answer in FORMATS.items()}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({name: row["exact"] for name, row in result.items()}, ensure_ascii=False))
print(json.dumps(result, ensure_ascii=False))
