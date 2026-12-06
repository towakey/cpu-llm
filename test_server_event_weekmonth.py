# week/month-granularity date resolution: range-time writes resolve to absolute ranges at write time,
# range queries aggregate both range-events and day-precision events inside the range (Q24)
import json
import os
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/server_event_weekmonth.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_wm_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_wm_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "test_wm_importance.json")
Path(os.environ["IMPORTANCE_PATH"]).unlink(missing_ok=True)
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "test_wm_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_wm_experience.jsonl")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
os.environ["MEMORY_TODAY"] = "2026-12-09"  # Wednesday; 先週 = Nov 30..Dec 6, 先月 = Nov 1..30
for path in (os.environ["MEMORY_PATH"], os.environ["KNOWLEDGE_PATH"], os.environ["EXPERIENCE_INDEX_PATH"], os.environ["EXPERIENCE_PATH"]):
    Path(path).unlink(missing_ok=True)

sys.path.insert(0, str(ROOT))
import memory_server as srv

server = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
port = server.server_address[1]

def post(content):
    body = json.dumps({"messages": [{"role": "user", "content": content}], "temperature": 0.0, "max_tokens": 120}, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", data=body, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))["choices"][0]["message"]["content"]

post("先週映画を見ました")       # range write: resolves to Nov30-Dec6
post("3日前寿司を食べました")     # day write: Dec 6 — inside 先週 range
post("先月本を読みました")        # range write: Nov 1-30
post("昨日音楽を聞いた")          # day write: Dec 8 — this week, NOT in 先週

week_answer = post("先週は何をした？")
month_answer = post("先月は何をした？")
yesterday_answer = post("昨日は何をした？")
server.shutdown()
server.server_close()

def norm(text):
    return text.replace("・", "\n")
result = {
    "week_answer": week_answer,
    "week_has_movie": "映画を見ました" in week_answer,
    "week_has_sushi": "寿司を食べました" in week_answer,   # day-precision event inside range
    "week_no_music": "音楽" not in week_answer,            # this-week event excluded
    "week_no_book": "本を読みました" not in week_answer,     # last-month event excluded
    "month_answer": month_answer,
    "month_has_book": "本を読みました" in month_answer,
    "month_no_sushi": "寿司" not in month_answer,           # Dec 6 not in November
    "month_no_movie": "映画" not in month_answer,
    "yesterday_answer": yesterday_answer,
    "yesterday_has_music": "音楽" in yesterday_answer,
    "yesterday_no_movie": "映画" not in yesterday_answer,   # range events must not leak into day queries
    "yesterday_no_sushi": "寿司" not in yesterday_answer,
}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
ok_keys = [k for k, v in result.items() if isinstance(v, bool)]
print(json.dumps({k: result[k] for k in ok_keys}, ensure_ascii=False))
print("week:", repr(week_answer), "month:", repr(month_answer), "yesterday:", repr(yesterday_answer))
