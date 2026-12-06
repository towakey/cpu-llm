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
initial_music_counts = dict(srv.event_date_counts("昨日音楽を聞いた"))
initial_music_total = srv.event_count("昨日音楽を聞いた")
post("いや、昨日音楽を聞いたのは1回だけ")
srv.memory_state = None
music_topic_corrected = post("音楽の経験は？")
corrected_counts = dict(srv.event_date_counts("昨日音楽を聞いた"))
corrected_total = srv.event_count("昨日音楽を聞いた")
post("いや、2日前音楽を聞いたのは1回分違う")
srv.memory_state = None
music_topic_reduced = post("音楽の経験は？")
music_two_days_removed = post("2日前何をした？")
reduced_counts = dict(srv.event_date_counts("昨日音楽を聞いた"))
reduced_total = srv.event_count("昨日音楽を聞いた")
os.environ["MEMORY_TODAY"] = "2026-12-09"
post("昨日音楽を聞いた")
post("いや、昨日音楽を聞いていません")
srv.memory_state = None
music_two_days_after_delete = post("2日前何をした？")
music_yesterday_after_delete = post("昨日何をした？")
delete_counts = dict(srv.event_date_counts("昨日音楽を聞いた"))
post("昨日音楽を聞いた")
post("いや、昨日音楽を聞いたのでなく本を読んだ")
srv.memory_state = None
music_two_days_after_replace = post("2日前何をした？")
book_yesterday_after_replace = post("昨日何をした？")
replace_music_counts = dict(srv.event_date_counts("昨日音楽を聞いた"))
replace_book_counts = dict(srv.event_date_counts("昨日本を読んだ"))
post("昨日音楽を聞いた")
srv.memory_state = None
referenced_time = post("2日前何をした？")
post("いや、最後のは嘘")
srv.memory_state = None
bare_yesterday_after_delete = post("昨日何をした？")
bare_two_days_after_delete = post("2日前何をした？")
bare_counts = dict(srv.event_date_counts("昨日音楽を聞いた"))
all_reference = post("昨日何をした？")
post("いや、全部は嘘")
srv.memory_state = None
all_yesterday_after_delete = post("昨日何をした？")
all_music_unknown = post("音楽の経験は？")
all_book_unknown = post("本の経験は？")
all_music_counts = dict(srv.event_date_counts("昨日音楽を聞いた"))
all_book_counts = dict(srv.event_date_counts("昨日本を読んだ"))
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
    "music_date_counts_ok": initial_music_counts == {"2026-12-06": 1, "2026-12-07": 2} and initial_music_total == 3,
    "music_topic": music_topic,
    "music_topic_exact": music_topic == "2日前音楽を聞いた\n昨日音楽を2回聞いた。",
    "music_topic_corrected": music_topic_corrected,
    "music_topic_corrected_exact": music_topic_corrected == "2日前・昨日に音楽を聞いた。",
    "corrected_counts_ok": corrected_counts == {"2026-12-06": 1, "2026-12-07": 1} and corrected_total == 2,
    "music_topic_reduced_exact": music_topic_reduced == "昨日音楽を聞いた。",
    "music_two_days_removed_ok": music_two_days_removed == "2日前の経験はまだ覚えていません。",
    "reduced_counts_ok": reduced_counts == {"2026-12-07": 1} and reduced_total == 1,
    "music_two_days_after_delete_exact": music_two_days_after_delete == "2日前音楽を聞いた。",
    "music_yesterday_after_delete_ok": music_yesterday_after_delete == "昨日の経験はまだ覚えていません。",
    "delete_counts_ok": delete_counts == {"2026-12-07": 1},
    "music_two_days_after_replace_exact": music_two_days_after_replace == "2日前音楽を聞いた。",
    "book_yesterday_after_replace_exact": book_yesterday_after_replace == "昨日本を読んだ。",
    "replace_counts_ok": replace_music_counts == {"2026-12-07": 1} and replace_book_counts == {"2026-12-08": 1},
    "referenced_time_exact": referenced_time == "2日前音楽を聞いた。",
    "bare_yesterday_after_delete": bare_yesterday_after_delete,
    "bare_yesterday_after_delete_exact": bare_yesterday_after_delete == "昨日音楽を聞いた\n本を読んだ。",
    "bare_two_days_after_delete_ok": bare_two_days_after_delete == "2日前の経験はまだ覚えていません。",
    "bare_counts_ok": bare_counts == {"2026-12-08": 1},
    "all_reference_exact": all_reference == "昨日音楽を聞いた\n本を読んだ。",
    "all_yesterday_after_delete_ok": all_yesterday_after_delete == "昨日の経験はまだ覚えていません。",
    "all_music_unknown_ok": all_music_unknown == "音楽の経験はまだ覚えていません。",
    "all_book_after_delete": all_book_unknown,
    "all_book_unknown_ok": all_book_unknown == "5日前本を読んだ。",
    "all_counts_ok": all_music_counts == {} and all_book_counts == {},
}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
