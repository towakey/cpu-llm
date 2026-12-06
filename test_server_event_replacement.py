# end-to-end event correction test: replacement correction swaps the persistent event
import json
import os
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/server_event_replacement.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_event_replacement_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_event_replacement_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "test_event_replacement_knowledge_importance.json")
Path(os.environ["IMPORTANCE_PATH"]).unlink(missing_ok=True)
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "test_event_replacement_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_event_replacement_experience.jsonl")
os.environ.setdefault("COPY_EPISODE_PROMPT_BOOST", "4")
for path in (os.environ["MEMORY_PATH"], os.environ["KNOWLEDGE_PATH"], os.environ["EXPERIENCE_INDEX_PATH"], os.environ["EXPERIENCE_PATH"]):
    Path(path).unlink(missing_ok=True)

sys.path.insert(0, str(ROOT))
import memory_server as srv

assert srv.parse_event_write("昨日私は映画を見た") == ("映画", "昨日映画を見た")
assert srv.parse_event_write("昨日は私は映画を見た") == ("映画", "昨日映画を見た")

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


post("私は今日は音楽を聞いた")
subject_expected = "今日音楽を聞いた。"
subject_actual = post("音楽の経験は？")
post("今日寿司を食べました")
post("いや、今日寿司を食べていません。味噌汁を飲みました")
compound_expected = "今日味噌汁を飲みました。"
compound_actual = post("味噌汁の経験は？")
compound_unknown = post("寿司の経験は？")
post("今日寿司を作りました")
post("いや、今日寿司を食べていません")
mismatch_actual = post("寿司の経験は？")
post("昨日映画を見ました")
post("今日映画を見ました")
before = post("映画の経験は？")
post("いや、昨日映画を見たのでなく本を読んだ")
movie_expected = "今日映画を見ました。"
book_expected = "昨日本を読んだ。"
movie_actual = post("映画の経験は？")
book_actual = post("本の経験は？")
srv.memory_state = None
movie_after_evict = post("映画の経験は？")
book_after_evict = post("本の経験は？")
time_actual = post("昨日何をした？")
server.shutdown()
server.server_close()
result = {
    "subject_expected": subject_expected,
    "subject_actual": subject_actual,
    "subject_exact": subject_actual == subject_expected,
    "subject_index_ok": srv.experience_index.get("音楽") == ["今日音楽を聞いた"],
    "compound_expected": compound_expected,
    "compound_actual": compound_actual,
    "compound_exact": compound_actual == compound_expected,
    "compound_unknown_ok": compound_unknown == "寿司の経験はまだ覚えていません。",
    "compound_index_ok": srv.experience_index.get("味噌汁") == ["今日味噌汁を飲みました"],
    "mismatch_actual": mismatch_actual,
    "mismatch_exact": mismatch_actual == "今日寿司を作りました。",
    "mismatch_index_ok": srv.experience_index.get("寿司") == ["今日寿司を作りました"],
    "before": before,
    "movie_expected": movie_expected,
    "movie_actual": movie_actual,
    "movie_exact": movie_actual == movie_expected,
    "book_expected": book_expected,
    "book_actual": book_actual,
    "book_exact": book_actual == book_expected,
    "movie_after_evict_exact": movie_after_evict == movie_expected,
    "book_after_evict_exact": book_after_evict == book_expected,
    "time_actual": time_actual,
    "time_exact": time_actual == "昨日本を読んだ。",
    "movie_index_ok": srv.experience_index.get("映画") == ["今日映画を見ました"],
    "book_index_ok": srv.experience_index.get("本") == ["昨日本を読んだ"],
    "order_ok": "昨日映画を見ました" not in srv.experience_index.get("__order__", []) and "昨日本を読んだ" in srv.experience_index.get("__order__", []),
    "count_ok": "昨日映画を見ました" not in srv.experience_index.get("__counts__", {}),
}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
