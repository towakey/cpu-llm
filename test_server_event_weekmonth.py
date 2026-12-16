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
post("先週末舞台を見た")          # weekend range write: Dec 5-6
post("3日前寿司を食べました")     # day write: Dec 6 — inside 先週末/先週 ranges
post("先月本を読みました")        # range write: Nov 1-30
post("昨日音楽を聞いた")          # day write: Dec 8 — this week, NOT in 先週
post("今週末展覧会を見る")        # current-weekend future range write: Dec 12-13
post("3日前証明書を書いた")       # Dec 6 — inside 先週末/先週 ranges
post("昨日証明書を書いた")        # Dec 8 — this week, outside both ranges
srv.memory_state = None

certificate_week_answer = post("先週証明書を書いた？")
certificate_weekend_answer = post("先週末証明書を書いた？")
certificate_month_answer = post("先月証明書を書いた？")
certificate_woless_week_answer = post("先週証明書書いた？")
certificate_woless_month_answer = post("先月証明書書いた？")
week_answer = post("先週は何をした？")
weekend_answer = post("先週末は何をした？")
current_weekend_answer = post("今週末は何をする？")
month_answer = post("先月は何をした？")
yesterday_answer = post("昨日は何をした？")
server.shutdown()
server.server_close()

def norm(text):
    return text.replace("・", "\n")
result = {
    "certificate_week_exact": certificate_week_answer == "3日前証明書を書いた。",
    "certificate_weekend_exact": certificate_weekend_answer == "3日前証明書を書いた。",
    # month-scope query with only out-of-range certificate memories: post-#847 the truthful
    # answer is the honest fallback (memories exist but not in November — claiming
    # `証明書の経験はまだ覚えていません` would be the misleading denial #847 removed).
    # accept either honest form, never an echo of the write
    "certificate_month_unknown": (
        ("覚えていません" in certificate_month_answer or "上手く答えられません" in certificate_month_answer)
        and "証明書を書いた" not in certificate_month_answer
    ),
    "certificate_woless_week_exact": certificate_woless_week_answer == "3日前証明書を書いた。",
    "certificate_woless_month_unknown": (
        ("覚えていません" in certificate_woless_month_answer or "上手く答えられません" in certificate_woless_month_answer)
        and "証明書を書いた" not in certificate_woless_month_answer
    ),
    "week_answer": week_answer,
    "week_has_movie": "映画を見ました" in week_answer,
    "week_has_sushi": "寿司を食べました" in week_answer,   # day-precision event inside range
    "week_no_music": "音楽" not in week_answer,            # this-week event excluded
    "week_no_book": "本を読みました" not in week_answer,     # last-month event excluded
    "weekend_answer": weekend_answer,
    "weekend_has_stage": "舞台を見た" in weekend_answer,
    "weekend_has_sushi": "寿司を食べました" in weekend_answer,  # Dec 6 inside weekend range
    "weekend_no_movie": "映画を見ました" not in weekend_answer,  # wider 先週 range stays out of weekend bucket
    "weekend_no_music": "音楽" not in weekend_answer,
    "week_preserves_weekend_prefix": "先週末舞台を見た" in week_answer,
    "current_weekend_answer": current_weekend_answer,
    "current_weekend_has_exhibition": "展覧会を見る予定" in current_weekend_answer,
    "current_weekend_no_music": "音楽" not in current_weekend_answer,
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
print("week:", repr(week_answer), "weekend:", repr(weekend_answer), "current_weekend:", repr(current_weekend_answer), "month:", repr(month_answer), "yesterday:", repr(yesterday_answer))
