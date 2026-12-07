import json
import os
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/server_event_absolute_date.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_event_absolute_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_event_absolute_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "test_event_absolute_importance.json")
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "test_event_absolute_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_event_absolute_experience.jsonl")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
for path in (os.environ["MEMORY_PATH"], os.environ["KNOWLEDGE_PATH"], os.environ["IMPORTANCE_PATH"], os.environ["EXPERIENCE_INDEX_PATH"], os.environ["EXPERIENCE_PATH"]):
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


os.environ["MEMORY_TODAY"] = "2026-12-07"
post("12月5日に映画を見た")
absolute = post("12月5日は何をした？")
relative = post("2日前は何をした？")
topic = post("映画の経験は？")
index_event = srv.experience_index.get("映画", [None])[0]
stored_dates = dict(srv.event_date_counts(index_event)) if index_event else {}
post("いや、12月5日に映画を見たのは2回だけ")
srv.memory_state = None
corrected = post("映画の経験は？")
corrected_dates = dict(srv.event_date_counts(index_event)) if index_event else {}
post("2025年12月31日に本を読んだ")
yearly = post("2025年12月31日は何をした？")
yearly_date = srv.event_write_date(srv.experience_index.get("本", [""])[0])
adjunct_parse = srv.parse_event_write("12月5日に駅でそばを食べた")
os.environ["MEMORY_TODAY"] = "2026-01-03"
rollover_date = srv.absolute_date_for_time("12月31日")
server.shutdown()
server.server_close()
result = {
    "absolute": absolute,
    "relative": relative,
    "topic": topic,
    "corrected": corrected,
    "yearly": yearly,
    "index_event": index_event,
    "absolute_exact": absolute == "12月5日映画を見た。",
    "relative_exact": relative == "2日前映画を見た。",
    "topic_exact": topic == "2日前映画を見た。",
    "index_exact": index_event == "12月5日映画を見た",
    "date_exact": stored_dates == {"2026-12-05": 1},
    "corrected_exact": corrected == "2日前映画を2回見た。",
    "corrected_date_exact": corrected_dates == {"2026-12-05": 2},
    "yearly_exact": yearly == "2025年12月31日本を読んだ。",
    "yearly_date_exact": yearly_date == "2025-12-31",
    "adjunct_parse_exact": adjunct_parse == ("そば", "12月5日そばを駅で食べた"),
    "rollover_date_exact": rollover_date == "2025-12-31",
}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
