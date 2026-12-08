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
post("12月8日に会議を確認する")
future_absolute = post("12月8日は何をする？")
future_plan = post("12月8日の予定は？")
future_index_event = srv.experience_index.get("会議", [None])[0]
future_stored_dates = dict(srv.event_date_counts(future_index_event)) if future_index_event else {}
post("12月9日に書類を提出します")
polite_future_absolute = post("12月9日は何をする？")
polite_future_index_event = srv.experience_index.get("書類", [None])[0]
os.environ["MEMORY_TODAY"] = "2026-12-08"
srv.memory_state = None
past_plan_today = post("今日は何をした？")
os.environ["MEMORY_TODAY"] = "2026-12-09"
srv.memory_state = None
past_plan_yesterday = post("昨日は何をした？")
polite_past_plan_today = post("今日は何をした？")
post("今日書類を提出した")
confirmed_polite_events = list(srv.experience_index.get("書類", []))
srv.memory_state = None
confirmed_polite_actual = post("今日は何をした？")
post("明日資料を確認する")
post("明日写真を撮る")
os.environ["MEMORY_TODAY"] = "2026-12-10"
post("今日資料を確認した")
post("今日写真を印刷した")
confirmed_dictionary_events = list(srv.experience_index.get("資料", []))
srv.memory_state = None
confirmed_dictionary_topic = post("資料の経験は？")
photo_events = list(srv.experience_index.get("写真", []))
post("明日出張を準備する")
post("明後日検査を受ける")
post("12月13日に契約を確認します")
post("明日面接を受ける")
post("明日面接をキャンセルした")
cancel_direct_events = list(srv.experience_index.get("面接", []))
post("明日出張を準備するのはやめた")
cancel_action_events = list(srv.experience_index.get("出張", []))
post("明後日の検査はキャンセル")
cancel_nominal_events = list(srv.experience_index.get("検査", []))
post("いや、12月13日に契約を確認するのをやめた")
cancel_prefixed_events = list(srv.experience_index.get("契約", []))
srv.memory_state = None
cancel_query = post("12月13日は何をする？")
post("明日資料を確認する")
post("明日資料を検査する")
ambiguous_before = list(srv.experience_index.get("資料", []))
post("明日の資料はキャンセル")
ambiguous_after = list(srv.experience_index.get("資料", []))
post("12月14日に議事録を確認する")
post("12月14日に議事録を確認します")
duplicate_surface_index = list(srv.experience_index.get("議事録", []))
srv.memory_state = None
duplicate_surface_query = post("12月14日は何をする？")
post("12月15日に報告を作成します")
post("12月15日に報告を作成する")
reverse_surface_index = list(srv.experience_index.get("報告", []))
srv.memory_state = None
reverse_surface_query = post("12月15日は何をする？")
post("12月16日に荷物を取る")
post("12月16日に荷物を取ります")
srv.memory_state = None
godan_surface_query = post("12月16日は何をする？")
post("12月18日に手続きを確認する")
post("12月18日に手続きを確認します")
post("12月18日の手続きはキャンセル")
duplicate_cancel_events = list(srv.experience_index.get("手続き", []))
post("12月20日に漫画を読む")
post("12月21日に手紙を書く")
post("12月22日に切符を買う")
post("12月23日に雑誌を読む")
post("12月24日に小説を読みます")
post("12月25日に席を取ります")
os.environ["MEMORY_TODAY"] = "2026-12-20"
post("今日漫画を読んだ")
srv.memory_state = None
godan_casual_topic = post("漫画の経験は？")
os.environ["MEMORY_TODAY"] = "2026-12-21"
post("今日手紙を書きました")
srv.memory_state = None
godan_polite_topic = post("手紙の経験は？")
os.environ["MEMORY_TODAY"] = "2026-12-22"
post("今日切符を買った")
srv.memory_state = None
godan_buy_topic = post("切符の経験は？")
os.environ["MEMORY_TODAY"] = "2026-12-23"
post("今日雑誌を読み直した")
srv.memory_state = None
godan_compound_topic = post("雑誌の経験は？")
os.environ["MEMORY_TODAY"] = "2026-12-24"
post("今日小説を読んだ")
srv.memory_state = None
polite_mixed_topic = post("小説の経験は？")
os.environ["MEMORY_TODAY"] = "2026-12-25"
post("今日席を取った")
srv.memory_state = None
godan_ru_topic = post("席の経験は？")
os.environ["MEMORY_TODAY"] = "2026-01-03"
rollover_date = srv.absolute_date_for_time("12月31日")
future_rollover_date = srv.absolute_date_for_time("1月2日", future=True)
post("2027年1月2日に展覧会を見に行く")
os.environ["MEMORY_TODAY"] = "2027-01-02"
post("今日展覧会を見に行った")
compound_movement_events = list(srv.experience_index.get("展覧会", []))
srv.memory_state = None
compound_movement_topic = post("展覧会の経験は？")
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
    "future_absolute": future_absolute,
    "future_plan": future_plan,
    "future_index_event": future_index_event,
    "polite_future_absolute": polite_future_absolute,
    "polite_future_index_event": polite_future_index_event,
    "future_absolute_exact": future_absolute == "12月8日会議を確認する予定。",
    "future_plan_exact": future_plan == "12月8日会議を確認する予定。",
    "future_index_exact": future_index_event == "12月8日会議を確認する予定",
    "future_date_exact": future_stored_dates == {"2026-12-08": 1},
    "polite_future_absolute_exact": polite_future_absolute == "12月9日書類を提出します。",
    "polite_future_index_exact": polite_future_index_event == "12月9日書類を提出します",
    "past_plan_today": past_plan_today,
    "past_plan_yesterday": past_plan_yesterday,
    "polite_past_plan_today": polite_past_plan_today,
    "past_plan_today_exact": past_plan_today == "今日会議を確認する予定でした。",
    "past_plan_yesterday_exact": past_plan_yesterday == "昨日会議を確認する予定でした。",
    "polite_past_plan_today_exact": polite_past_plan_today == "今日「書類を提出します」という予定でした。",
    "confirmed_polite_events": confirmed_polite_events,
    "confirmed_polite_actual": confirmed_polite_actual,
    "confirmed_dictionary_events": confirmed_dictionary_events,
    "photo_events": photo_events,
    "confirmed_polite_index_exact": confirmed_polite_events == ["12月9日書類を提出します", "今日書類を提出した"],
    "confirmed_polite_exact": confirmed_polite_actual == "今日書類を提出した。",
    "confirmed_dictionary_index_exact": confirmed_dictionary_events == ["明日資料を確認する予定", "今日資料を確認した"],
    "confirmed_dictionary_topic": confirmed_dictionary_topic,
    "confirmed_dictionary_topic_exact": confirmed_dictionary_topic == "今日資料を確認した。",
    "mismatched_plan_kept": "明日写真を撮る予定" in photo_events and "今日写真を印刷した" in photo_events,
    "cancel_direct_events": cancel_direct_events,
    "cancel_action_events": cancel_action_events,
    "cancel_nominal_events": cancel_nominal_events,
    "cancel_prefixed_events": cancel_prefixed_events,
    "cancel_query": cancel_query,
    "cancel_direct_exact": cancel_direct_events == [],
    "cancel_action_exact": cancel_action_events == [],
    "cancel_nominal_exact": cancel_nominal_events == [],
    "cancel_prefixed_exact": cancel_prefixed_events == [],
    "cancel_query_exact": cancel_query == "12月13日の予定はまだ覚えていません。",
    "ambiguous_cancel_conservative": ambiguous_before == ambiguous_after and "明日資料を確認する予定" in ambiguous_after and "明日資料を検査する予定" in ambiguous_after,
    "duplicate_surface_index_exact": duplicate_surface_index == ["12月14日議事録を確認する予定", "12月14日議事録を確認します"],
    "duplicate_surface_exact": duplicate_surface_query == "12月14日議事録を確認します。",
    "reverse_surface_index_exact": reverse_surface_index == ["12月15日報告を作成します", "12月15日報告を作成する予定"],
    "reverse_surface_exact": reverse_surface_query == "12月15日報告を作成する予定。",
    "godan_surface_kept": godan_surface_query == "12月16日荷物を取る予定\n荷物を取ります。",
    "duplicate_cancel_exact": duplicate_cancel_events == [],
    "duplicate_cancel_events": duplicate_cancel_events,
    "godan_casual_exact": godan_casual_topic == "今日漫画を読んだ。",
    "godan_polite_exact": godan_polite_topic == "今日手紙を書きました。",
    "godan_buy_exact": godan_buy_topic == "今日切符を買った。",
    "godan_compound_kept": godan_compound_topic == "12月23日雑誌を読む予定\n今日雑誌を読み直した。",
    "godan_casual_topic": godan_casual_topic,
    "godan_polite_topic": godan_polite_topic,
    "godan_buy_topic": godan_buy_topic,
    "godan_compound_topic": godan_compound_topic,
    "polite_mixed_exact": polite_mixed_topic == "今日小説を読んだ。",
    "godan_ru_exact": godan_ru_topic == "今日席を取った。",
    "polite_mixed_topic": polite_mixed_topic,
    "godan_ru_topic": godan_ru_topic,
    "compound_movement_events": compound_movement_events,
    "compound_movement_index_exact": compound_movement_events == ["2027年1月2日展覧会を見に行く予定", "今日展覧会を見に行った"],
    "compound_movement_exact": compound_movement_topic == "今日展覧会を見に行った。",
    "compound_movement_topic": compound_movement_topic,
    "compound_movement_form_exact": srv.past_action_surface_match("見に行きました", "見に行った") and srv.future_plan_action_matches("見に行く予定", "見に行った"),
    "duplicate_surface_query": duplicate_surface_query,
    "reverse_surface_query": reverse_surface_query,
    "godan_surface_query": godan_surface_query,
    "rollover_date_exact": rollover_date == "2025-12-31",
    "future_rollover_date_exact": future_rollover_date == "2027-01-02",
}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
