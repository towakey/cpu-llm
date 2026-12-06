# end-to-end repeated event test: duplicate experience writes keep counts without duplicating order entries
import json
import os
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/server_event_repetition.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_event_repetition_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_event_repetition_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "test_event_repetition_knowledge_importance.json")
Path(os.environ["IMPORTANCE_PATH"]).unlink(missing_ok=True)
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "test_event_repetition_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_event_repetition_experience.jsonl")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
for path in (os.environ["MEMORY_PATH"], os.environ["KNOWLEDGE_PATH"], os.environ["EXPERIENCE_INDEX_PATH"], os.environ["EXPERIENCE_PATH"]):
    Path(path).unlink(missing_ok=True)

sys.path.insert(0, str(ROOT))
import memory_server as srv

server = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
port = server.server_address[1]


def post(content):
    body = json.dumps({"messages": [{"role": "user", "content": content}], "temperature": 0.0, "max_tokens": 120}, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))["choices"][0]["message"]["content"]


post("昨日映画を見ました")
initial = post("映画の経験は？")
for event in ("昨日映画を見ました", "今日映画を見ました"):
    post(event)
expected = "昨日映画を2回見ました\n今日映画を見ました。"
actual = post("映画の経験は？")
srv.memory_state = None
after_evict = post("映画の経験は？")
time_expected = "昨日映画を2回見ました。"
time_actual = post("昨日何をした？")
server.shutdown()
server.server_close()
result = {
    "initial_exact": initial == "昨日映画を見ました。",
    "expected": expected,
    "actual": actual,
    "exact": actual == expected,
    "after_evict_exact": after_evict == expected,
    "time_expected": time_expected,
    "time_actual": time_actual,
    "time_exact": time_actual == time_expected,
    "count_ok": srv.experience_index.get("__counts__", {}).get("昨日映画を見ました") == 2,
    "unique_event_ok": srv.experience_index.get("映画") == ["昨日映画を見ました", "今日映画を見ました"],
    "order_ok": srv.experience_index.get("__order__", []).count("昨日映画を見ました") == 1,
}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
