# end-to-end relative day event memory test
import json
import os
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/server_event_relative_time.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_event_relative_time_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_event_relative_time_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "test_event_relative_time_knowledge_importance.json")
Path(os.environ["IMPORTANCE_PATH"]).unlink(missing_ok=True)
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "test_event_relative_time_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_event_relative_time_experience.jsonl")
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


os.environ["MEMORY_TODAY"] = "2026-12-06"
post("おととい映画を見ました")
post("二日前本を読んだ")
expected = "2日前映画を見ました\n本を読んだ。"
actual = post("2日前は何をした？")
synonym = post("一昨日何をした？")
srv.memory_state = None
after_evict = post("おとといは何をした？")
os.environ["MEMORY_TODAY"] = "2026-12-07"
srv.memory_state = None
next_day = post("3日前は何をした？")
yesterday = post("昨日何をした？")
unknown = post("4日前何をした？")
post("昨日音楽を聞いた")
os.environ["MEMORY_TODAY"] = "2026-12-08"
post("昨日音楽を聞いた")
srv.memory_state = None
music_yesterday = post("昨日何をした？")
music_two_days = post("2日前何をした？")
post("昨日音楽を聞いた")
srv.memory_state = None
music_yesterday_twice = post("昨日何をした？")
music_two_days_after = post("2日前何をした？")
music_topic = post("音楽の経験は？")
server.shutdown()
server.server_close()
result = {
    "expected": expected,
    "actual": actual,
    "exact": actual == expected,
    "synonym_exact": synonym == expected,
    "after_evict_exact": after_evict == expected,
    "next_day": next_day,
    "next_day_exact": next_day == "3日前映画を見ました\n本を読んだ。",
    "yesterday_ok": yesterday == "昨日の経験はまだ覚えていません。",
    "unknown_ok": unknown == "4日前の経験はまだ覚えていません。",
    "index_ok": srv.experience_index.get("映画") == ["2日前映画を見ました"] and srv.experience_index.get("本") == ["2日前本を読んだ"],
    "dates_ok": srv.experience_index.get("__dates__", {}).get("2日前映画を見ました") == {"2026-12-04": 1} and srv.experience_index.get("__dates__", {}).get("2日前本を読んだ") == {"2026-12-04": 1},
    "music_yesterday": music_yesterday,
    "music_yesterday_exact": music_yesterday == "昨日音楽を聞いた。",
    "music_two_days_exact": music_two_days == "2日前音楽を聞いた。",
    "music_yesterday_twice_exact": music_yesterday_twice == "昨日音楽を2回聞いた。",
    "music_two_days_after_exact": music_two_days_after == "2日前音楽を聞いた。",
    "music_date_counts_ok": srv.experience_index.get("__dates__", {}).get("昨日音楽を聞いた") == {"2026-12-06": 1, "2026-12-07": 2} and srv.event_count("昨日音楽を聞いた") == 3,
    "music_topic": music_topic,
    "music_topic_exact": music_topic == "2日前音楽を聞いた\n昨日音楽を2回聞いた。",
}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
