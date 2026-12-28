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


def post_messages(messages):
    body = json.dumps({"messages": messages, "temperature": 0.0, "max_tokens": 120}, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))["choices"][0]["message"]["content"]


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
for _ in range(2):
    post("昨日また映画を見ました")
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
post("昨日漫画を読みました")
post("昨日また漫画を読みました")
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
post("8日前友達と水族館に行った")
movement_companion_count_ack = post("いや、8日前友達と水族館に行ったのは2回だけ")
srv.memory_state = None
movement_companion_count = post("水族館の経験は？")
movement_companion_wrong_adjunct = srv.parse_event_correction("いや、8日前駅で水族館に行ったのは2回だけ") is None
post("7日前友達と遊園地に行った")
post("7日前また友達と遊園地に行った")
movement_companion_reduction_ack = post("いや、7日前友達と遊園地に行ったのは1回分違う")
srv.memory_state = None
movement_companion_reduced = post("遊園地の経験は？")
post("6日前駅で美術館に行った")
movement_place_count_ack = post("いや、6日前駅で美術館に行ったのは2回だけ")
srv.memory_state = None
movement_place_count = post("美術館の経験は？")
post("5日前東京から帰った")
movement_source_count_ack = post("いや、5日前東京から帰ったのは2回だけ")
srv.memory_state = None
movement_source_count = post("東京の経験は？")
post("9日前植物園に友達と行った")
movement_late_companion_count_ack = post("いや、9日前植物園に友達と行ったのは2回だけ")
srv.memory_state = None
movement_late_companion_count = post("植物園の経験は？")
movement_late_wrong_companion = srv.parse_event_correction("いや、9日前植物園に母と行ったのは2回だけ") is None
post("6日前駅で科学館に友達と行った")
post("6日前また駅で科学館に友達と行った")
movement_late_reduction_ack = post("いや、6日前駅で科学館に友達と行ったのは1回分違う")
srv.memory_state = None
movement_late_reduced = post("科学館の経験は？")
post("先週小説を読んだ")
object_range_count_ack = post("いや、先週小説を読んだのは2回だけ")
srv.memory_state = None
object_range_count = post("小説の経験は？")
object_range_mismatch = srv.parse_event_correction("いや、先月小説を読んだのは2回だけ") is None
post("先週映画館に行った")
movement_range_count_ack = post("いや、先週映画館に行ったのは2回だけ")
srv.memory_state = None
movement_range_count = post("映画館の経験は？")
movement_range_mismatch = srv.parse_event_correction("いや、先月映画館に行ったのは2回だけ") is None
post("先週末友達とプールに行った")
post("先週末また友達とプールに行った")
movement_range_reduction_ack = post("いや、先週末友達とプールに行ったのは1回分違う")
srv.memory_state = None
movement_range_reduced = post("プールの経験は？")
post("4日前たくさん動物園に行った")
movement_quantity_count_rejected = srv.parse_event_correction("いや、4日前動物園に行ったのは2回だけ") is None
movement_quantity_original = post("動物園の経験は？")
post("昨日2回画帖を見た")
srv.memory_state = None
explicit_quantity_object_initial = post("画帖の経験は？")
explicit_quantity_object_count3_ack = post("いや、昨日画帖を見たのは3回だけ")
srv.memory_state = None
explicit_quantity_object_count3 = post("画帖の経験は？")
explicit_quantity_object_count1_ack = post("いや、昨日画帖を見たのは1回だけ")
srv.memory_state = None
explicit_quantity_object_count1 = post("画帖の経験は？")
post("4日前2回昆虫館に行った")
srv.memory_state = None
explicit_quantity_movement_initial = post("昆虫館の経験は？")
explicit_quantity_movement_count3_ack = post("いや、4日前昆虫館に行ったのは3回だけ")
srv.memory_state = None
explicit_quantity_movement_count3 = post("昆虫館の経験は？")
explicit_quantity_movement_count1_ack = post("いや、4日前昆虫館に行ったのは1回だけ")
srv.memory_state = None
explicit_quantity_movement_count1 = post("昆虫館の経験は？")
post("昨日2回暗記した")
srv.memory_state = None
suru_count_initial = post("暗記の経験は？")
suru_count3_ack = post("いや、昨日暗記したのは3回だけ")
srv.memory_state = None
suru_count3 = post("暗記の経験は？")
suru_reduction_ack = post("いや、昨日暗記したのは1回分違う")
srv.memory_state = None
suru_reduced = post("暗記の経験は？")
suru_count1_ack = post("いや、昨日暗記したのは1回だけ")
srv.memory_state = None
suru_count1 = post("暗記の経験は？")
post("昨日2回起きた")
srv.memory_state = None
intrans_count_initial = post("起きの経験は？")
intrans_count3_ack = post("いや、昨日起きたのは3回だけ")
srv.memory_state = None
intrans_count3 = post("起きの経験は？")
intrans_reduction_ack = post("いや、昨日起きたのは1回分違う")
srv.memory_state = None
intrans_reduced = post("起きの経験は？")
post("昨日友達と2回筆記した")
suru_adjunct_count_ack = post("いや、昨日友達と筆記したのは3回だけ")
srv.memory_state = None
suru_adjunct_count = post("筆記の経験は？")
suru_wrong_adjunct_rejected = srv.parse_event_correction("いや、昨日母と筆記したのは2回だけ") is None
post("昨日2回複写した")
bare_count3_ack = post("いや、3回だけ")
srv.memory_state = None
bare_count3 = post("複写の経験は？")
bare_count1_ack = post("いや、1回だけ")
srv.memory_state = None
bare_count1 = post("複写の経験は？")
bare_count_variants_ok = all(
    srv.parse_event_correction(text) is not None
    for text in ("いや、3回だけです", "いや、3回だった", "いや、3回でした", "いや、3回です", "いや、三回だけ")
)
post("昨日音写した")
post("今日音写した")
post("音写の経験は？")
bare_count_ambiguous_rejected = srv.parse_event_correction("いや、3回だけ") is None
post("昨日3分間暗譜した")
duration_suru_ack = post("いや、1時間だけ")
srv.memory_state = None
duration_suru = post("暗譜の経験は？")
duration_suru_index_ok = "昨日1時間暗譜した" in srv.experience_index.get("暗譜", []) and "昨日3分間暗譜した" not in srv.experience_index.get("暗譜", [])
post("昨日母と3分間歩いた")
duration_intrans_ack = post("いや、30分だけ")
srv.memory_state = None
duration_intrans = post("歩きの経験は？")
post("昨日写真集を3分間見た")
duration_object_ack = post("いや、2時間半だけ")
srv.memory_state = None
duration_object = post("写真集の経験は？")
duration_variants_ok = all(
    srv.BARE_DURATION_CORRECTION_RE.fullmatch(text[len("いや、"):])
    for text in ("いや、1時間だけです", "いや、30分だった", "いや、2時間半でした", "いや、45分です", "いや、一時間だけ")
)
post("昨日2回暗写した")
duration_count_target_rejected = srv.parse_event_correction("いや、1時間だけ") is None
post("昨日たくさん音読した")
duration_adverb_target_rejected = srv.parse_event_correction("いや、1時間だけ") is None
post("明日3分間墨書する")
duration_future_suru_ack = post("いや、1時間だけ")
srv.memory_state = None
duration_future_suru = post("墨書の経験は？")
post("明日母と3分間天文館に行く")
duration_future_movement_ack = post("いや、30分だけ")
srv.memory_state = None
duration_future_movement = post("天文館の経験は？")
post("明日3分間泳ぐ")
duration_future_intrans_ack = post("いや、1時間だけ")
srv.memory_state = None
duration_future_intrans = post("泳ぎの経験は？")
duration_future_intrans_adjunct_replacement = srv.duration_replaced_event_text("走り", "明日母と1時間半走る予定", "30分") == "明日母と30分走る予定"
duration_future_intrans_polite_replacement = srv.duration_replaced_event_text("泳ぎ", "明日3分間泳ぎます", "1時間") == "明日1時間泳ぎます"
duration_future_polite_parse_ok = srv.parse_event_write("明日3分間天文館に行きます") == ("天文館", "明日3分間天文館に行きます")
history_write_target_ack_initial = post("昨日2回写経した")
post("昨日3分間速記した")
history_write_target_ack = post_messages([
    {"role": "user", "content": "昨日2回写経した"},
    {"role": "assistant", "content": history_write_target_ack_initial},
    {"role": "user", "content": "いや、3回だけ"},
])
history_write_target_counts_ok = srv.experience_index.get("__counts__", {}).get("昨日2回写経した") == 3 and srv.experience_index.get("__counts__", {}).get("昨日3分間速記した") == 1
history_query_target_write_ack = post("昨日2回筆写した")
history_query_target_answer = post("筆写の経験は？")
post("昨日3分間写譜した")
history_query_target_ack = post_messages([
    {"role": "user", "content": "昨日2回筆写した"},
    {"role": "assistant", "content": history_query_target_write_ack},
    {"role": "user", "content": "筆写の経験は？"},
    {"role": "assistant", "content": history_query_target_answer},
    {"role": "user", "content": "いや、3回だけ"},
])
history_query_target_counts_ok = srv.experience_index.get("__counts__", {}).get("昨日2回筆写した") == 3 and srv.experience_index.get("__counts__", {}).get("昨日3分間写譜した") == 1
post("3分間速写した")
duration_multidate_event = srv.experience_index.get("速写", [None])[0]
if duration_multidate_event:
    srv.experience_index.setdefault("__dates__", {})[duration_multidate_event] = {"2026-12-08": 1, "2026-12-09": 1}
duration_multidate_rejected = srv.parse_event_correction("いや、1時間だけ") is None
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
    "movement_companion_count_ack": movement_companion_count_ack == "はい。",
    "movement_companion_count_exact": movement_companion_count == "8日前友達と水族館に2回行った。",
    "movement_companion_count_index_ok": srv.experience_index.get("__counts__", {}).get("8日前友達と水族館に行った") == 2,
    "movement_companion_wrong_adjunct": movement_companion_wrong_adjunct,
    "movement_companion_reduction_ack": movement_companion_reduction_ack == "はい。",
    "movement_companion_reduced_exact": movement_companion_reduced == "7日前友達と遊園地に行った。",
    "movement_companion_reduced_index_ok": srv.experience_index.get("__counts__", {}).get("7日前友達と遊園地に行った") == 1,
    "movement_place_count_ack": movement_place_count_ack == "はい。",
    "movement_place_count_exact": movement_place_count == "6日前駅で美術館に2回行った。",
    "movement_place_count_index_ok": srv.experience_index.get("__counts__", {}).get("6日前駅で美術館に行った") == 2,
    "movement_source_count_ack": movement_source_count_ack == "はい。",
    "movement_source_count_exact": movement_source_count == "5日前東京から2回帰った。",
    "movement_source_count_index_ok": srv.experience_index.get("__counts__", {}).get("5日前東京から帰った") == 2,
    "movement_late_companion_count_ack": movement_late_companion_count_ack == "はい。",
    "movement_late_companion_count_exact": movement_late_companion_count == "9日前友達と植物園に2回行った。",
    "movement_late_companion_count_index_ok": srv.experience_index.get("__counts__", {}).get("9日前友達と植物園に行った") == 2,
    "movement_late_wrong_companion": movement_late_wrong_companion,
    "movement_late_reduction_ack": movement_late_reduction_ack == "はい。",
    "movement_late_reduced_exact": movement_late_reduced == "6日前友達と駅で科学館に行った。",
    "movement_late_reduced_index_ok": srv.experience_index.get("__counts__", {}).get("6日前友達と駅で科学館に行った") == 1,
    "object_range_count_ack": object_range_count_ack == "はい。",
    "object_range_count_exact": object_range_count == "先週小説を2回読んだ。",
    "object_range_count_index_ok": srv.experience_index.get("__counts__", {}).get("先週小説を読んだ") == 2,
    "object_range_mismatch": object_range_mismatch,
    "movement_range_count_ack": movement_range_count_ack == "はい。",
    "movement_range_count_exact": movement_range_count == "先週映画館に2回行った。",
    "movement_range_count_index_ok": srv.experience_index.get("__counts__", {}).get("先週映画館に行った") == 2,
    "movement_range_mismatch": movement_range_mismatch,
    "movement_range_reduction_ack": movement_range_reduction_ack == "はい。",
    "movement_range_reduced_exact": movement_range_reduced == "先週末友達とプールに行った。",
    "movement_range_reduced_index_ok": srv.experience_index.get("__counts__", {}).get("先週末友達とプールに行った") == 1,
    "movement_quantity_count_rejected": movement_quantity_count_rejected,
    "movement_quantity_original": movement_quantity_original == "4日前たくさん動物園に行った。",
    "explicit_quantity_object_initial_exact": explicit_quantity_object_initial == "昨日画帖を2回見た。",
    "explicit_quantity_object_count3_ack": explicit_quantity_object_count3_ack == "はい。",
    "explicit_quantity_object_count3_exact": explicit_quantity_object_count3 == "昨日画帖を3回見た。",
    "explicit_quantity_object_count1_ack": explicit_quantity_object_count1_ack == "はい。",
    "explicit_quantity_object_count1_exact": explicit_quantity_object_count1 == "昨日画帖を見た。",
    "explicit_quantity_movement_initial_exact": explicit_quantity_movement_initial == "4日前昆虫館に2回行った。",
    "explicit_quantity_movement_count3_ack": explicit_quantity_movement_count3_ack == "はい。",
    "explicit_quantity_movement_count3_exact": explicit_quantity_movement_count3 == "4日前昆虫館に3回行った。",
    "explicit_quantity_movement_count1_ack": explicit_quantity_movement_count1_ack == "はい。",
    "explicit_quantity_movement_count1_exact": explicit_quantity_movement_count1 == "4日前昆虫館に行った。",
    "suru_count_initial_exact": suru_count_initial == "昨日2回暗記した。",
    "suru_count3_ack": suru_count3_ack == "はい。",
    "suru_count3_exact": suru_count3 == "昨日3回暗記した。",
    "suru_reduction_ack": suru_reduction_ack == "はい。",
    "suru_reduced_exact": suru_reduced == "昨日2回暗記した。",
    "suru_count1_ack": suru_count1_ack == "はい。",
    "suru_count1_exact": suru_count1 == "昨日暗記した。",
    "intrans_count_initial_exact": intrans_count_initial == "昨日2回起きた。",
    "intrans_count3_ack": intrans_count3_ack == "はい。",
    "intrans_count3_exact": intrans_count3 == "昨日3回起きた。",
    "intrans_reduction_ack": intrans_reduction_ack == "はい。",
    "intrans_reduced_exact": intrans_reduced == "昨日2回起きた。",
    "suru_adjunct_count_ack": suru_adjunct_count_ack == "はい。",
    "suru_adjunct_count_exact": suru_adjunct_count == "昨日友達と3回筆記した。",
    "suru_wrong_adjunct_rejected": suru_wrong_adjunct_rejected,
    "bare_count3_ack": bare_count3_ack == "はい。",
    "bare_count3_exact": bare_count3 == "昨日3回複写した。",
    "bare_count1_ack": bare_count1_ack == "はい。",
    "bare_count1_exact": bare_count1 == "昨日複写した。",
    "bare_count_variants_ok": bare_count_variants_ok,
    "bare_count_ambiguous_rejected": bare_count_ambiguous_rejected,
    "duration_suru_ack": duration_suru_ack == "はい。",
    "duration_suru_exact": duration_suru == "昨日1時間暗譜した。",
    "duration_suru_index_ok": duration_suru_index_ok,
    "duration_intrans_ack": duration_intrans_ack == "はい。",
    "duration_intrans_exact": duration_intrans == "昨日母と30分歩いた。",
    "duration_object_ack": duration_object_ack == "はい。",
    "duration_object_exact": duration_object == "昨日写真集を2時間半見た。",
    "duration_variants_ok": duration_variants_ok,
    "duration_count_target_rejected": duration_count_target_rejected,
    "duration_adverb_target_rejected": duration_adverb_target_rejected,
    "duration_future_suru_ack": duration_future_suru_ack == "はい。",
    "duration_future_suru_exact": duration_future_suru == "明日1時間墨書する予定。",
    "duration_future_movement_ack": duration_future_movement_ack == "はい。",
    "duration_future_movement_exact": duration_future_movement == "明日母と30分天文館に行く予定。",
    "duration_future_intrans_ack": duration_future_intrans_ack == "はい。",
    "duration_future_intrans_exact": duration_future_intrans == "明日1時間泳ぐ予定。",
    "duration_future_intrans_adjunct_replacement": duration_future_intrans_adjunct_replacement,
    "duration_future_intrans_polite_replacement": duration_future_intrans_polite_replacement,
    "duration_future_polite_parse_ok": duration_future_polite_parse_ok,
    "history_write_target_ack": history_write_target_ack == "はい。",
    "history_write_target_counts_ok": history_write_target_counts_ok,
    "history_query_target_ack": history_query_target_ack == "はい。",
    "history_query_target_counts_ok": history_query_target_counts_ok,
    "duration_multidate_rejected": duration_multidate_event is not None and duration_multidate_rejected,
    "delete_ok": "映画" not in srv.experience_index,
    "order_ok": "昨日映画を見ました" not in srv.experience_index.get("__order__", []),
    "count_ok": "昨日映画を見ました" not in srv.experience_index.get("__counts__", {}),
}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
