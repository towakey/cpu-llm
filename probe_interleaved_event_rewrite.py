import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULT = ROOT / "results" / "test_interleaved_event_rewrite.json"
spec = importlib.util.spec_from_file_location("srv", ROOT / "memory_server.py")
srv = importlib.util.module_from_spec(spec)
sys.modules["srv"] = srv
spec.loader.exec_module(srv)

EVENTS = ["昨日音楽を聞きました", "今日音楽を録音しました", "今朝音楽を編集しました"]
PROMPT = "ユーザー: 音楽の経験は？\n応答: "

srv.memory_state = None
rows = []
for count in (1, 2, 3):
    srv.reconsolidate_text(srv.canonical_event_text("音楽", EVENTS[:count]))
    expected = "\n".join(EVENTS[:count]) + "。"
    actual, _, tokens = srv.generate(PROMPT, max_tokens=120, temperature=0.0, memory_text="")
    rows.append({"count": count, "expected": expected, "actual": actual, "exact": actual == expected, "completion_tokens": tokens})
result = {"exact": all(row["exact"] for row in rows), "rows": rows}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
