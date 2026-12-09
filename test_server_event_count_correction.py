# end-to-end event count correction test
import json
import os
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/server_event_count_correction.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_event_count_correction_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_event_count_correction_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "test_event_count_correction_knowledge_importance.json")
Path(os.environ["IMPORTANCE_PATH"]).unlink(missing_ok=True)
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "test_event_count_correction_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_event_count_correction_experience.jsonl")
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


for _ in range(3):
    post("昨日映画を見ました")
initial = post("映画の経験は？")
post("いや、昨日映画を見たのは2回だけ")
count2 = post("映画の経験は？")
srv.memory_state = None
count2_after_evict = post("映画の経験は？")
post("いや、昨日映画を見たのは1回分違う")
reduced = post("映画の経験は？")
post("いや、昨日映画を見たのは一回だけ")
count1 = post("映画の経験は？")
time_actual = post("昨日何をした？")
post("いや、昨日映画を見たのは0回だけ")
zero_unknown = post("映画の経験は？")
for _ in range(2):
    post("昨日漫画を読みました")
post("今日音楽を聞いた")
post("漫画の経験は？")
post("いや、そのうち一回は違う")
bare_reduced = post("漫画の経験は？")
post("今日家でカレーを食べた")
post("いや、今日家でカレーを食べたのは2回だけ")
place_count = post("カレーの経験は？")
post("今日駅で一人でそばを食べた")
post("いや、今日駅で一人でそばを食べたのは2回だけ")
multi_place_count = post("そばの経験は？")
post("今日駅で友達と一緒にうどんを食べた")
post("いや、今日駅で友達と一緒にうどんを食べたのは2回だけ")
companion_count = post("うどんの経験は？")
post("9日前図書館に行った")
movement_count_ack = post("いや、9日前図書館に行ったのは2回だけ")
srv.memory_state = None
movement_count = post("図書館の経験は？")
movement_reduction_ack = post("いや、9日前図書館に行ったのは1回分違う")
srv.memory_state = None
movement_reduced = post("図書館の経験は？")
post("7日前彼が博物館に行った")
movement_subject_count_ack = post("いや、7日前彼が博物館に行ったのは2回だけ")
srv.memory_state = None
movement_subject_count = post("博物館の経験は？")
movement_subject_missing = srv.parse_event_correction("いや、7日前博物館に行ったのは2回だけ") is None
server.shutdown()
server.server_close()
result = {
    "initial": initial,
    "initial_exact": initial == "昨日映画を3回見ました。",
    "count2": count2,
    "count2_exact": count2 == "昨日映画を2回見ました。",
    "count2_after_evict_exact": count2_after_evict == "昨日映画を2回見ました。",
    "reduced": reduced,
    "reduced_exact": reduced == "昨日映画を見ました。",
    "count1": count1,
    "count1_exact": count1 == "昨日映画を見ました。",
    "time_actual": time_actual,
    "time_exact": time_actual == "昨日映画を見ました。",
    "zero_unknown_ok": zero_unknown == "映画の経験はまだ覚えていません。",
    "bare_reduced": bare_reduced,
    "bare_reduced_exact": bare_reduced == "昨日漫画を読みました。",
    "bare_count_ok": srv.experience_index.get("__counts__", {}).get("今日音楽を聞いた") == 1,
    "place_count": place_count,
    "place_count_exact": place_count == "今日カレーを家で2回食べた。",
    "place_count_index_ok": srv.experience_index.get("__counts__", {}).get("今日カレーを家で食べた") == 2,
    "multi_place_count": multi_place_count,
    "multi_place_count_exact": multi_place_count == "今日そばを駅で一人で2回食べた。",
    "multi_place_count_index_ok": srv.experience_index.get("__counts__", {}).get("今日そばを駅で一人で食べた") == 2,
    "companion_count": companion_count,
    "companion_count_exact": companion_count == "今日うどんを駅で友達と一緒に2回食べた。",
    "companion_count_index_ok": srv.experience_index.get("__counts__", {}).get("今日うどんを駅で友達と一緒に食べた") == 2,
    "movement_count_ack": movement_count_ack == "はい。",
    "movement_count_exact": movement_count == "9日前図書館に2回行った。",
    "movement_count_index_ok": srv.experience_index.get("__counts__", {}).get("9日前図書館に行った") == 1,
    "movement_reduction_ack": movement_reduction_ack == "はい。",
    "movement_reduced_exact": movement_reduced == "9日前図書館に行った。",
    "movement_subject_count_ack": movement_subject_count_ack == "はい。",
    "movement_subject_count_exact": movement_subject_count == "7日前彼が博物館に2回行った。",
    "movement_subject_count_index_ok": srv.experience_index.get("__counts__", {}).get("7日前彼が博物館に行った") == 2,
    "movement_subject_missing": movement_subject_missing,
    "delete_ok": "映画" not in srv.experience_index,
    "order_ok": "昨日映画を見ました" not in srv.experience_index.get("__order__", []),
    "count_ok": "昨日映画を見ました" not in srv.experience_index.get("__counts__", {}),
}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
