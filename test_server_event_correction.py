# end-to-end event correction test: negative correction deletes the matching persistent event
import json
import os
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
RESULT = ROOT / os.environ.get("RESULT", "results/server_event_correction.json")
os.environ["MEMORY_PATH"] = str(ROOT / "results" / "test_event_correction_memory.pt")
os.environ["KNOWLEDGE_PATH"] = str(ROOT / "results" / "test_event_correction_knowledge.json")
os.environ["IMPORTANCE_PATH"] = str(ROOT / "results" / "test_event_correction_knowledge_importance.json")
Path(os.environ["IMPORTANCE_PATH"]).unlink(missing_ok=True)
os.environ["EXPERIENCE_INDEX_PATH"] = str(ROOT / "results" / "test_event_correction_index.json")
os.environ["EXPERIENCE_PATH"] = str(ROOT / "results" / "test_event_correction_experience.jsonl")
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
post("今日映画を見ました")
before = post("映画の経験は？")
post("いや、昨日映画を見ていません")
expected = "今日映画を見ました。"
actual = post("映画の経験は？")
srv.memory_state = None
after_evict = post("映画の経験は？")
time_unknown = post("昨日何をした？")
post("今日音楽を聞いた")
post("映画の経験は？")
post("いや、最後のは嘘")
bare_unknown = post("映画の経験は？")
post("昨日母と舞台を見た")
polite_negative_correction_ack = post("いや、昨日母と舞台を見ませんでした")
srv.memory_state = None
polite_negative_correction_query = post("舞台の経験は？")
post("3日前番茶飲んだ")
drop_negative_correction_ack = post("いや、3日前番茶飲まなかった")
drop_negative_correction_immediate = post("番茶の経験は？")
srv.memory_state = None
drop_negative_correction_query = post("番茶の経験は？")
post("4日前歯医者に行った")
movement_negative_correction_ack = post("いや、4日前歯医者に行きませんでした")
srv.memory_state = None
movement_negative_correction_query = post("歯医者の経験は？")
post("5日前笑った")
intrans_negative_correction_ack = post("いや、5日前笑わなかった")
srv.memory_state = None
intrans_negative_correction_query = post("笑いの経験は？")
post("6日前暗記した")
suru_negative_correction_ack = post("いや、6日前暗記しなかった")
hearsay_fact_write = post("仙台は東北の都市だって")
srv.memory_state = None
hearsay_fact_query = post("仙台は？")
hearsay_fav_write = post("好きな飲み物はコーヒーだって")
srv.memory_state = None
hearsay_fav_query = post("好きな飲み物は？")
hearsay_tte_write = post("好きな食べ物って寿司なんだ")
srv.memory_state = None
hearsay_tte_query = post("好きな食べ物は？")
post("札幌は北海道の都市です")
post("札幌は雪の街です")
fact_retract_ack = post("いや、札幌は雪の街じゃない")
srv.memory_state = None
fact_retract_query = post("札幌は？")
fact_retract_unknown = post("いや、札幌は人口が多くない")
post("好きな野菜はトマトです")
fav_retract_ack = post("いや、好きな野菜はトマトじゃない")
srv.memory_state = None
fav_retract_query = post("好きな野菜は？")
post("60日前パスタを食べた")
te_negative_correction_ack = post("いや、60日前パスタ食べてない")
srv.memory_state = None
te_negative_correction_query = post("パスタの経験は？")
post("61日前オペラを見た")
yappa_te_correction_ack = post("やっぱ61日前オペラ見てない")
srv.memory_state = None
yappa_te_correction_query = post("オペラの経験は？")
post("62日前烏龍茶を飲んだ")
tte_write_ok = post("好きなお茶って烏龍茶なんだ")
srv.memory_state = None
tte_write_query = post("好きなお茶は？")
srv.memory_state = None
suru_negative_correction_query = post("暗記の経験は？")
post("8日前絵本を読みました")
timeless_object_correction_ack = post("いや、絵本を読みませんでした")
srv.memory_state = None
timeless_object_correction_query = post("絵本の経験は？")
post("9日前切符買った")
timeless_drop_correction_ack = post("いや、切符買わなかった")
srv.memory_state = None
timeless_drop_correction_query = post("切符の経験は？")
post("10日前医院に行った")
timeless_movement_correction_ack = post("いや、医院に行きませんでした")
srv.memory_state = None
timeless_movement_correction_query = post("医院の経験は？")
post("11日前泣いた")
timeless_intrans_correction_ack = post("いや、泣かなかった")
srv.memory_state = None
timeless_intrans_correction_query = post("泣きの経験は？")
post("12日前整理した")
timeless_suru_correction_ack = post("いや、整理しなかった")
srv.memory_state = None
timeless_suru_correction_query = post("整理の経験は？")
post("13日前母と雑誌を読んだ")
timeless_broad_correction_ack = post("いや、雑誌を読まなかった")
srv.memory_state = None
timeless_broad_correction_query = post("雑誌の経験は？")
post("14日前色紙を書いた")
post("15日前色紙を書いた")
timeless_ambiguous_correction = srv.parse_event_correction("いや、色紙を書かなかった") is None
srv.memory_state = None
timeless_ambiguous_query = post("色紙の経験は？")
post("16日前小説を読んだ")
bare_object_negative_ack = post("いや、読まなかった")
srv.memory_state = None
bare_object_negative_query = post("小説の経験は？")
post("17日前商店に行った")
bare_movement_negative_ack = post("いや、行かなかった")
srv.memory_state = None
bare_movement_negative_query = post("商店の経験は？")
post("18日前泳いだ")
bare_intrans_negative_ack = post("いや、泳がなかった")
srv.memory_state = None
bare_intrans_negative_query = post("泳ぎの経験は？")
post("19日前父と新聞を読んだ")
bare_broad_negative_ack = post("いや、読みませんでした")
srv.memory_state = None
bare_broad_negative_query = post("新聞の経験は？")
post("20日前彼が漫画を読んだ")
bare_subject_negative_ack = post("いや、読まなかった")
srv.memory_state = None
bare_subject_negative_query = post("漫画の経験は？")
post("21日前ラジオを聞いた")
bare_action_mismatch = srv.parse_event_correction("いや、見なかった") is None
post("23日前短歌を読まなかった")
positive_timeless_correction_ack = post("いや、短歌を読んだ")
srv.memory_state = None
positive_timeless_correction_query = post("短歌の経験は？")
post("24日前版画を見なかった")
positive_bare_correction_ack = post("いや、見た")
srv.memory_state = None
positive_bare_correction_query = post("版画の経験は？")
post("25日前病院に行きませんでした")
positive_bare_movement_ack = post("いや、行きました")
srv.memory_state = None
positive_bare_movement_query = post("病院の経験は？")
post("26日前歩かなかった")
positive_bare_intrans_ack = post("いや、歩いた")
srv.memory_state = None
positive_bare_intrans_query = post("歩きの経験は？")
post("27日前母と写真を見なかった")
positive_bare_broad_ack = post("いや、見た")
srv.memory_state = None
positive_bare_broad_query = post("写真の経験は？")
post("28日前記事を読まなかった")
positive_explicit_time_ack = post("いや、28日前記事を読んだ")
srv.memory_state = None
positive_explicit_time_query = post("記事の経験は？")
post("29日前予習しなかった")
positive_suru_correction_ack = post("いや、予習した")
srv.memory_state = None
positive_suru_correction_query = post("予習の経験は？")
post("31日前脚本を読まなかった")
positive_time_mismatch = srv.parse_event_correction("いや、30日前脚本を読んだ") is None
positive_action_mismatch = srv.parse_event_correction("いや、31日前脚本を聞いた") is None
post("30日前彼が劇画を読まなかった")
positive_subject_bare_ack = post("いや、読んだ")
srv.memory_state = None
positive_subject_bare_query = post("劇画の経験は？")
post("32日前母と絵画を見なかった")
positive_narrow_timeless_ack = post("いや、絵画を見た")
srv.memory_state = None
positive_narrow_timeless_query = post("絵画の経験は？")
post("33日前母と彫刻を見なかった")
positive_inverse_adjunct_mismatch = srv.parse_event_correction("いや、父と彫刻を見た") is None
post("34日前復習をしなかった")
suru_cross_inverse_ack = post("いや、復習した")
srv.memory_state = None
suru_cross_inverse_query = post("復習の経験は？")
post("35日前演習しなかった")
suru_cross_object_inverse_ack = post("いや、演習をした")
srv.memory_state = None
suru_cross_object_inverse_query = post("演習の経験は？")
post("36日前勉強した")
suru_cross_negative_ack = post("いや、勉強をしなかった")
srv.memory_state = None
suru_cross_negative_query = post("勉強の経験は？")
post("37日前音読した")
bare_suru_negative_ack = post("いや、しなかった")
srv.memory_state = None
bare_suru_negative_query = post("音読の経験は？")
post("38日前筆写をした")
bare_suru_object_negative_ack = post("いや、しませんでした")
srv.memory_state = None
bare_suru_object_negative_query = post("筆写の経験は？")
post("39日前製図しなかった")
bare_suru_positive_ack = post("いや、した")
srv.memory_state = None
bare_suru_positive_query = post("製図の経験は？")
post("40日前翻訳をしなかった")
bare_suru_object_positive_ack = post("いや、しました")
srv.memory_state = None
bare_suru_object_positive_query = post("翻訳の経験は？")
post("41日前彼が市民病院に行った")
bare_subject_movement_ack = post("いや、行かなかった")
srv.memory_state = None
bare_subject_movement_query = post("市民病院の経験は？")
post("42日前彼が暗算した")
bare_subject_suru_ack = post("いや、しなかった")
srv.memory_state = None
bare_subject_suru_query = post("暗算の経験は？")
post("43日前彼が解析をした")
bare_subject_suru_object_ack = post("いや、しませんでした")
srv.memory_state = None
bare_subject_suru_object_query = post("解析の経験は？")
post("44日前彼は疲れた")
bare_subject_intrans_ack = post("いや、疲れなかった")
srv.memory_state = None
bare_subject_intrans_query = post("疲れの経験は？")
post("45日前彼は走った")
subjectless_dated_intrans_mismatch = srv.parse_event_correction("いや、45日前走らなかった") is None
subjectless_dated_intrans_positive_kept = srv.experience_index.get("走り") == ["45日前彼が走った"]
post("46日前彼は踊った")
explicit_subject_intrans_ack = post("いや、46日前彼は踊らなかった")
explicit_subject_intrans_write_ok = srv.experience_index.get("踊り") == ["46日前彼が踊らなかった"]
post("5日前落語を見た")
post("3日前落語を見た")
date_topic_delete_ack = post("いや、3日前の落語は嘘")
srv.memory_state = None
date_topic_delete_query = post("落語の経験は？")
post("6日前講演を聞いた")
post("4日前講演を聞いた")
date_only_delete_ack = post("いや、6日前のは嘘")
srv.memory_state = None
date_only_delete_query = post("講演の経験は？")
dated_missing_delete = srv.parse_event_correction("いや、2日前の講演は嘘") is None
post("8日前速読をした")
post("6日前速読をした")
date_only_negative_ack = post("いや、6日前はしなかった")
srv.memory_state = None
date_only_negative_query = post("速読の経験は？")
post("8日前速記しなかった")
post("6日前速記しなかった")
date_only_positive_ack = post("いや、6日前はした")
srv.memory_state = None
date_only_positive_query = post("速記の経験は？")
post("5日前筆記をしなかった")
post("3日前筆記をしなかった")
date_topic_positive_ack = post("いや、3日前の筆記はしました")
srv.memory_state = None
date_topic_positive_query = post("筆記の経験は？")
post("5日前精読をした")
post("3日前精読をした")
date_topic_negative_ack = post("いや、3日前の精読はしなかった")
srv.memory_state = None
date_topic_negative_query = post("精読の経験は？")
post("2日前速読をした")
post("2日前速読を母とした")
dated_ambiguous_polarity = srv.parse_event_correction("いや、2日前の速読はしなかった") is None
post("5日前朗読をした")
post("3日前朗読をした")
post("2日前朗読をした")
post("朗読の経験は？")
multi_topic_delete_ack = post("いや、最後の2件は嘘")
srv.memory_state = None
multi_topic_delete_query = post("朗読の経験は？")
multi_topic_insufficient = srv.parse_event_correction("いや、最後の2件は嘘") is None
post("2020年1月2日彼が素描をした")
post("2020年1月2日彼が色彩をした")
post("2020年1月2日母とプラネタリウムを見た")
post("2020年1月2日彼は何をした？")
multi_time_delete_ack = post("いや、最後の2件は嘘")
srv.memory_state = None
multi_time_subject_query = post("2020年1月2日彼は何をした？")
multi_time_general_query = post("2020年1月2日何をした？")
post("7日前母とコンサートを見た")
negative_correction_adjunct_mismatch = srv.parse_event_correction("いや、7日前父とコンサートを見ませんでした") is None
negative_correction_time_mismatch = srv.parse_event_correction("いや、8日前母とコンサートを見ませんでした") is None
negative_correction_action_mismatch = srv.parse_event_correction("いや、7日前母とコンサートを聞かなかった") is None
negative_correction_particle_mismatch = srv.parse_event_correction("いや、4日前歯医者へ行きませんでした") is None
srv.memory_state = None
negative_correction_mismatch_query = post("コンサートの経験は？")
adjadd_w = post("昨日浪曲を見た")
adjadd_c = post("いや、母と見た")
adjadd_q = post("浪曲の経験は？")
adjadd_ok = "浪曲を母と見た" in adjadd_q
adjadd_place_w = post("昨日音曲を聞いた")
adjadd_place_c = post("いや、寄席で聞いた")
adjadd_place_q = post("音曲の経験は？")
adjadd_place_ok = "音曲を寄席で聞いた" in adjadd_place_q
adjadd_mismatch_w = post("昨日義太夫を聞いた")
adjadd_mismatch_c = post("いや、母と見た")
adjadd_mismatch_q = post("義太夫の経験は？")
adjadd_mismatch_safe = "母と" not in adjadd_mismatch_q
redate_w = post("昨日謡曲を見た")
redate_c = post("いや、一昨日だった")
redate_ototoi = post("一昨日何をした？")
redate_kinou = post("昨日何をした？")
redate_moved = "謡曲" in redate_ototoi and "謡曲" not in redate_kinou
redate_plan_w = post("明日文楽に行く")
redate_plan_c = post("いや、明後日に変更になった")
redate_plan_asu = post("明日の予定は？")
redate_plan_sar = post("明後日の予定は？")
redate_plan_ok = "文楽" in redate_plan_sar and "文楽" not in redate_plan_asu
redate_swap_w = post("昨日素謡を聞いた")
redate_swap_c = post("いや、昨日じゃなくて一昨日だ")
redate_swap_q = post("一昨日何をした？")
redate_swap_ok = "素謡" in redate_swap_q
jitsuha_write = post("実は蛇はかっこいい")
jitsuha_query = post("蛇は？")
jitsuha_key_ok = "かっこいい" in jitsuha_query and "実" not in srv.knowledge_index
jitsuha_comp_rejected = not srv.is_fact_write("実は餃子より焼きそばが好き") and srv.latest_user_memory_text([{"role": "user", "content": "実は餃子より焼きそばが好き"}]) == "" and "実" not in srv.knowledge_index
birthday_write = post("私の入籍日は4月1日")
birthday_itsu = post("私の入籍日はいつ？")
birthday_dakke = post("入籍日いつだっけ")
name_quotative_write = post("うちのハムスターはチョコっていう")
name_quotative_query = post("ハムスターは何？")
post("好きな花は紫陽花です")
fact_replace_ack = post("いや、紫陽花じゃなくて朝顔")
srv.memory_state = None
fact_replace_query = post("好きな花は？")
fact_replace_no_prefix = srv.parse_fact_replacement("紫陽花じゃなくて朝顔") is None
fact_replace_event_safe = srv.parse_fact_replacement("東京じゃなくて大阪に行った") is None
post("福岡は屋台の街です")
post("いや、屋台の街じゃなくて博多の街")
srv.memory_state = None
fact_replace_generic_query = post("福岡は？")
post("昨日雛祭りを見た")
topic_redate = post("いや、雛祭りは一昨日だった")
topic_redate_query = post("雛祭りいつ見たんだっけ")
topic_redate_ok = "はい" in topic_redate and ("一昨日" in topic_redate_query or "2日前" in topic_redate_query)
post("昨日盆踊りを見た")
topic_adjadd = post("いや、盆踊りは母と見た")
topic_adjadd_query = post("盆踊りを見たっけ？")
topic_adjadd_ok = "はい" in topic_adjadd and "母と" in topic_adjadd_query

post("来週末キャンプに行く")
wodrop_cancel = post("やっぱりキャンプ行かないことにした")
wodrop_cancel_query = post("来週末は何かある？")
wodrop_cancel_ok = "はい" in wodrop_cancel and "覚えていません" in wodrop_cancel_query

post("沖縄行きたい")
desire_cancel = post("やっぱり沖縄行きたくない")
desire_after = post("やりたいことある？")
desire_cancel_ok = "はい" in desire_cancel and "覚えていません" in desire_after

post("牛乳買わなきゃ")
iranai_cancel = post("やっぱり牛乳いらない")
iranai_after = post("予定を全部教えて")
iranai_cancel_ok = "はい" in iranai_cancel and "牛乳" not in iranai_after

post("明日美容院に行く")
resched = post("やっぱり明後日になった")
resched_asatte = post("明後日は何かある？")
resched_asu = post("明日は何かある？")
resched_ok = "はい" in resched and "美容院" in resched_asatte and "美容院" not in resched_asu

# wave-417: issue #16 object-change correction truthful adjunct merge —
# explicit-in-input beats inherited for companion/target components
post("4日前花に水をやった")
post("いや、昨日は猫に餌をやった")
w417_target_old = post("花の経験は？")
w417_target_new = post("猫の経験は？")
w417_target_surface = list(srv.experience_index.get("餌", []))
post("3日前じいじと時代劇を見た")
post("いや、3日前ばあばと紙芝居を見た")
w417_comp_old = post("じいじの経験は？")
w417_comp_new = post("ばあばの経験は？")
w417_comp_surface = list(srv.experience_index.get("紙芝居", []))
post("先週じいじと時代劇を見た")
post("いや、先週紙芝居を見た")
w417_inherit_surface = list(srv.experience_index.get("紙芝居", []))
post("先々週計測館で時代劇を見た")
post("いや、先々週映画館で紙芝居を見た")
w417_place_surface = list(srv.experience_index.get("紙芝居", []))
w417_place_old = post("計測館の経験は？")

post("6日前猫に餌をやった")
post("いや、6日前ばあばと餌をやった")
w419_target_kept = list(srv.experience_index.get("餌", []))
w419_cat = post("猫の経験は？")
post("7日前猫に餌をやった")
post("いや、7日前犬に餌をやった")
w419_samepart_surface = [event for event in list(srv.experience_index.get("餌", [])) if "7日前" in event]
post("8日前じいじと時代劇を見た")
post("いや、8日前一人で時代劇を見た")
w419_solo_surface = [event for event in list(srv.experience_index.get("時代劇", [])) if "8日前" in event]

post("5日前じいじと花に水をやった")
post("いや、5日前ばあばとお茶をやった")
w417_mixed_surface = list(srv.experience_index.get("お茶", []))

server.shutdown()
server.server_close()

result = {
    "before": before,
    "expected": expected,
    "actual": actual,
    "exact": actual == expected,
    "after_evict_exact": after_evict == expected,
    "time_unknown_ok": time_unknown == "昨日の経験はまだ覚えていません。",
    "bare_unknown_ok": bare_unknown == "映画の経験はまだ覚えていません。",
    "bare_delete_ok": "映画" not in srv.experience_index,
    "music_ok": srv.experience_index.get("音楽") == ["今日音楽を聞いた"],
    "polite_negative_correction_ack": polite_negative_correction_ack == "はい。",
    "polite_negative_correction_exact": polite_negative_correction_query == "昨日舞台を母と見ませんでした。",
    "polite_negative_correction_query_actual": polite_negative_correction_query,
    "polite_negative_delete_ok": "昨日舞台を母と見た" not in srv.experience_index.get("舞台", []),
    "polite_negative_write_ok": srv.experience_index.get("舞台") == ["昨日舞台を母と見ませんでした"],
    "delete_ok": "今日映画を見ました" not in srv.experience_index.get("__order__", []),
    "order_ok": "昨日映画を見ました" not in srv.experience_index.get("__order__", []),
    "hearsay_fact_exact": hearsay_fact_query == "東北の都市です。",
    "hearsay_fact_actual": hearsay_fact_query,
    "hearsay_fact_write_ok": hearsay_fact_write == "はい。",
    "hearsay_fav_exact": hearsay_fav_query == "コーヒーです。",
    "hearsay_tte_exact": hearsay_tte_query == "寿司です。",
    "fact_retract_ack": fact_retract_ack == "はい。",
    "fact_retract_exact": fact_retract_query == "北海道の都市です。",
    "fact_retract_actual": fact_retract_query,
    "fact_retract_unknown_honest": "上手く答えられません" in fact_retract_unknown,
    "fav_retract_ack": fav_retract_ack == "はい。",
    "fav_retract_unknown": "知りません" in fav_retract_query,
    "te_negative_correction_ack": te_negative_correction_ack == "はい。",
    "te_negative_correction_exact": te_negative_correction_query == "60日前パスタを食べなかった。",
    "te_negative_correction_actual": te_negative_correction_query,
    "yappa_te_correction_ack": yappa_te_correction_ack == "はい。",
    "yappa_te_correction_exact": yappa_te_correction_query == "61日前オペラを見なかった。",
    "yappa_te_correction_actual": yappa_te_correction_query,
    "tte_favorite_write_exact": tte_write_ok == "はい。",
    "tte_favorite_query_exact": tte_write_query == "烏龍茶です。",
    "tte_favorite_query_actual": tte_write_query,
    "drop_negative_correction_ack": drop_negative_correction_ack == "はい。",
    "drop_negative_correction_immediate_exact": drop_negative_correction_immediate == "3日前番茶を飲まなかった。",
    "drop_negative_correction_immediate_actual": drop_negative_correction_immediate,
    "drop_negative_correction_exact": drop_negative_correction_query == "3日前番茶を飲まなかった。",
    "drop_negative_correction_actual": drop_negative_correction_query,
    "drop_negative_write_ok": srv.experience_index.get("番茶") == ["3日前番茶を飲まなかった"],
    "movement_negative_correction_ack": movement_negative_correction_ack == "はい。",
    "movement_negative_correction_exact": movement_negative_correction_query == "4日前歯医者に行きませんでした。",
    "movement_negative_correction_actual": movement_negative_correction_query,
    "movement_negative_write_ok": srv.experience_index.get("歯医者") == ["4日前歯医者に行きませんでした"],
    "intrans_negative_correction_ack": intrans_negative_correction_ack == "はい。",
    "intrans_negative_correction_exact": intrans_negative_correction_query == "5日前笑わなかった。",
    "intrans_negative_correction_actual": intrans_negative_correction_query,
    "intrans_negative_write_ok": srv.experience_index.get("笑い") == ["5日前笑わなかった"],
    "suru_negative_correction_ack": suru_negative_correction_ack == "はい。",
    "suru_negative_correction_exact": suru_negative_correction_query == "6日前暗記しなかった。",
    "suru_negative_correction_actual": suru_negative_correction_query,
    "suru_negative_write_ok": srv.experience_index.get("暗記") == ["6日前暗記しなかった"],
    "timeless_object_correction_ack": timeless_object_correction_ack == "はい。",
    "timeless_object_correction_exact": timeless_object_correction_query == "8日前絵本を読みませんでした。",
    "timeless_object_write_ok": srv.experience_index.get("絵本") == ["8日前絵本を読みませんでした"],
    "timeless_drop_correction_ack": timeless_drop_correction_ack == "はい。",
    "timeless_drop_correction_exact": timeless_drop_correction_query == "9日前切符を買わなかった。",
    "timeless_drop_write_ok": srv.experience_index.get("切符") == ["9日前切符を買わなかった"],
    "timeless_movement_correction_ack": timeless_movement_correction_ack == "はい。",
    "timeless_movement_correction_exact": timeless_movement_correction_query == "10日前医院に行きませんでした。",
    "timeless_movement_write_ok": srv.experience_index.get("医院") == ["10日前医院に行きませんでした"],
    "timeless_intrans_correction_ack": timeless_intrans_correction_ack == "はい。",
    "timeless_intrans_correction_exact": timeless_intrans_correction_query == "11日前泣かなかった。",
    "timeless_intrans_write_ok": srv.experience_index.get("泣き") == ["11日前泣かなかった"],
    "timeless_suru_correction_ack": timeless_suru_correction_ack == "はい。",
    "timeless_suru_correction_exact": timeless_suru_correction_query == "12日前整理しなかった。",
    "timeless_suru_write_ok": srv.experience_index.get("整理") == ["12日前整理しなかった"],
    "timeless_broad_correction_ack": timeless_broad_correction_ack == "はい。",
    "timeless_broad_correction_exact": timeless_broad_correction_query == "13日前雑誌を読まなかった。",
    "timeless_broad_write_ok": srv.experience_index.get("雑誌") == ["13日前雑誌を読まなかった"],
    "timeless_ambiguous_correction": timeless_ambiguous_correction,
    "timeless_ambiguous_positive_ok": srv.experience_index.get("色紙") == ["14日前色紙を書いた", "15日前色紙を書いた"],
    "bare_object_negative_ack": bare_object_negative_ack == "はい。",
    "bare_object_negative_exact": bare_object_negative_query == "16日前小説を読まなかった。",
    "bare_object_write_ok": srv.experience_index.get("小説") == ["16日前小説を読まなかった"],
    "bare_movement_negative_ack": bare_movement_negative_ack == "はい。",
    "bare_movement_negative_exact": bare_movement_negative_query == "17日前商店に行かなかった。",
    "bare_movement_write_ok": srv.experience_index.get("商店") == ["17日前商店に行かなかった"],
    "bare_intrans_negative_ack": bare_intrans_negative_ack == "はい。",
    "bare_intrans_negative_exact": bare_intrans_negative_query == "18日前泳がなかった。",
    "bare_intrans_write_ok": srv.experience_index.get("泳ぎ") == ["18日前泳がなかった"],
    "bare_broad_negative_ack": bare_broad_negative_ack == "はい。",
    "bare_broad_negative_exact": bare_broad_negative_query == "19日前新聞を読みませんでした。",
    "bare_broad_write_ok": srv.experience_index.get("新聞") == ["19日前新聞を読みませんでした"],
    "bare_subject_negative_ack": bare_subject_negative_ack == "はい。",
    "bare_subject_negative_exact": bare_subject_negative_query == "20日前漫画を彼が読まなかった。",
    "bare_subject_negative_write_ok": srv.experience_index.get("漫画") == ["20日前漫画を彼が読まなかった"],
    "bare_action_mismatch": bare_action_mismatch,
    "bare_action_mismatch_positive_ok": srv.experience_index.get("ラジオ") == ["21日前ラジオを聞いた"],
    "positive_timeless_correction_ack": positive_timeless_correction_ack == "はい。",
    "positive_timeless_correction_exact": positive_timeless_correction_query == "23日前短歌を読んだ。",
    "positive_timeless_write_ok": srv.experience_index.get("短歌") == ["23日前短歌を読んだ"],
    "positive_bare_correction_ack": positive_bare_correction_ack == "はい。",
    "positive_bare_correction_exact": positive_bare_correction_query == "24日前版画を見た。",
    "positive_bare_write_ok": srv.experience_index.get("版画") == ["24日前版画を見た"],
    "positive_bare_movement_ack": positive_bare_movement_ack == "はい。",
    "positive_bare_movement_exact": positive_bare_movement_query == "25日前病院に行きました。",
    "positive_bare_movement_write_ok": srv.experience_index.get("病院") == ["25日前病院に行きました"],
    "positive_bare_intrans_ack": positive_bare_intrans_ack == "はい。",
    "positive_bare_intrans_exact": positive_bare_intrans_query == "26日前歩いた。",
    "positive_bare_intrans_write_ok": srv.experience_index.get("歩き") == ["26日前歩いた"],
    "positive_bare_broad_ack": positive_bare_broad_ack == "はい。",
    "positive_bare_broad_exact": positive_bare_broad_query == "27日前写真を見た。",
    "positive_bare_broad_write_ok": srv.experience_index.get("写真") == ["27日前写真を見た"],
    "positive_explicit_time_ack": positive_explicit_time_ack == "はい。",
    "positive_explicit_time_exact": positive_explicit_time_query == "28日前記事を読んだ。",
    "positive_explicit_time_write_ok": srv.experience_index.get("記事") == ["28日前記事を読んだ"],
    "positive_suru_correction_ack": positive_suru_correction_ack == "はい。",
    "positive_suru_correction_exact": positive_suru_correction_query == "29日前予習した。",
    "positive_suru_write_ok": srv.experience_index.get("予習") == ["29日前予習した"],
    "positive_time_mismatch": positive_time_mismatch,
    "positive_action_mismatch": positive_action_mismatch,
    "positive_subject_bare_ack": positive_subject_bare_ack == "はい。",
    "positive_subject_bare_exact": positive_subject_bare_query == "30日前劇画を彼が読んだ。",
    "positive_subject_bare_write_ok": srv.experience_index.get("劇画") == ["30日前劇画を彼が読んだ"],
    "positive_mismatch_negative_ok": srv.experience_index.get("脚本") == ["31日前脚本を読まなかった"],
    "positive_narrow_timeless_ack": positive_narrow_timeless_ack == "はい。",
    "positive_narrow_timeless_exact": positive_narrow_timeless_query == "32日前絵画を見た。",
    "positive_narrow_timeless_write_ok": srv.experience_index.get("絵画") == ["32日前絵画を見た"],
    "positive_inverse_adjunct_mismatch": positive_inverse_adjunct_mismatch,
    "positive_inverse_mismatch_negative_ok": srv.experience_index.get("彫刻") == ["33日前彫刻を母と見なかった"],
    "suru_cross_inverse_ack": suru_cross_inverse_ack == "はい。",
    "suru_cross_inverse_exact": suru_cross_inverse_query == "34日前復習した。",
    "suru_cross_inverse_write_ok": srv.experience_index.get("復習") == ["34日前復習した"],
    "suru_cross_object_inverse_ack": suru_cross_object_inverse_ack == "はい。",
    "suru_cross_object_inverse_exact": suru_cross_object_inverse_query == "35日前演習をした。",
    "suru_cross_object_inverse_write_ok": srv.experience_index.get("演習") == ["35日前演習をした"],
    "suru_cross_negative_ack": suru_cross_negative_ack == "はい。",
    "suru_cross_negative_exact": suru_cross_negative_query == "36日前勉強をしなかった。",
    "suru_cross_negative_write_ok": srv.experience_index.get("勉強") == ["36日前勉強をしなかった"],
    "bare_suru_negative_ack": bare_suru_negative_ack == "はい。",
    "bare_suru_negative_exact": bare_suru_negative_query == "37日前音読しなかった。",
    "bare_suru_negative_write_ok": srv.experience_index.get("音読") == ["37日前音読しなかった"],
    "bare_suru_object_negative_ack": bare_suru_object_negative_ack == "はい。",
    "bare_suru_object_negative_exact": bare_suru_object_negative_query == "38日前筆写をしませんでした。",
    "bare_suru_object_negative_write_ok": srv.experience_index.get("筆写") == ["38日前筆写をしませんでした"],
    "bare_suru_positive_ack": bare_suru_positive_ack == "はい。",
    "bare_suru_positive_exact": bare_suru_positive_query == "39日前製図した。",
    "bare_suru_positive_write_ok": srv.experience_index.get("製図") == ["39日前製図した"],
    "bare_suru_object_positive_ack": bare_suru_object_positive_ack == "はい。",
    "bare_suru_object_positive_exact": bare_suru_object_positive_query == "40日前翻訳をしました。",
    "bare_suru_object_positive_write_ok": srv.experience_index.get("翻訳") == ["40日前翻訳をしました"],
    "bare_subject_movement_ack": bare_subject_movement_ack == "はい。",
    "bare_subject_movement_exact": bare_subject_movement_query == "41日前彼が市民病院に行かなかった。",
    "bare_subject_movement_write_ok": srv.experience_index.get("市民病院") == ["41日前彼が市民病院に行かなかった"],
    "bare_subject_suru_ack": bare_subject_suru_ack == "はい。",
    "bare_subject_suru_exact": bare_subject_suru_query == "42日前彼が暗算しなかった。",
    "bare_subject_suru_write_ok": srv.experience_index.get("暗算") == ["42日前彼が暗算しなかった"],
    "bare_subject_suru_object_ack": bare_subject_suru_object_ack == "はい。",
    "bare_subject_suru_object_exact": bare_subject_suru_object_query == "43日前解析を彼がしませんでした。",
    "bare_subject_suru_object_write_ok": srv.experience_index.get("解析") == ["43日前解析を彼がしませんでした"],
    "bare_subject_intrans_ack": bare_subject_intrans_ack == "はい。",
    "bare_subject_intrans_exact": bare_subject_intrans_query == "44日前彼が疲れなかった。",
    "bare_subject_intrans_actual": bare_subject_intrans_query,
    "bare_subject_intrans_write_ok": srv.experience_index.get("疲れ") == ["44日前彼が疲れなかった"],
    "subjectless_dated_intrans_mismatch": subjectless_dated_intrans_mismatch,
    "subjectless_dated_intrans_positive_kept": subjectless_dated_intrans_positive_kept,
    "explicit_subject_intrans_ack": explicit_subject_intrans_ack == "はい。",
    "explicit_subject_intrans_write_ok": explicit_subject_intrans_write_ok,
    "date_topic_delete_ack": date_topic_delete_ack == "はい。",
    "date_topic_delete_exact": date_topic_delete_query == "5日前落語を見た。",
    "date_topic_delete_write_ok": srv.experience_index.get("落語") == ["5日前落語を見た"],
    "date_only_delete_ack": date_only_delete_ack == "はい。",
    "date_only_delete_exact": date_only_delete_query == "4日前講演を聞いた。",
    "date_only_delete_write_ok": srv.experience_index.get("講演") == ["4日前講演を聞いた"],
    "dated_missing_delete": dated_missing_delete,
    "date_only_negative_ack": date_only_negative_ack == "はい。",
    "date_only_negative_exact": date_only_negative_query == "8日前速読をした\n6日前速読をしなかった。",
    "date_only_negative_actual": date_only_negative_query,
    "date_only_negative_write_ok": srv.experience_index.get("速読") == ["8日前速読をした", "6日前速読をしなかった", "2日前速読をした", "2日前速読を母とした"],
    "date_only_positive_ack": date_only_positive_ack == "はい。",
    "date_only_positive_exact": date_only_positive_query == "8日前速記しなかった\n6日前速記した。",
    "date_only_positive_actual": date_only_positive_query,
    "date_only_positive_write_ok": srv.experience_index.get("速記") == ["8日前速記しなかった", "6日前速記した"],
    "date_topic_positive_ack": date_topic_positive_ack == "はい。",
    "date_topic_positive_exact": date_topic_positive_query == "5日前筆記をしなかった\n3日前筆記をしました。",
    "date_topic_positive_actual": date_topic_positive_query,
    "date_topic_positive_write_ok": srv.experience_index.get("筆記") == ["5日前筆記をしなかった", "3日前筆記をしました"],
    "date_topic_negative_ack": date_topic_negative_ack == "はい。",
    "date_topic_negative_exact": date_topic_negative_query == "5日前精読をした\n3日前精読をしなかった。",
    "date_topic_negative_write_ok": srv.experience_index.get("精読") == ["5日前精読をした", "3日前精読をしなかった"],
    "dated_ambiguous_polarity": dated_ambiguous_polarity,
    "multi_topic_delete_ack": multi_topic_delete_ack == "はい。",
    "multi_topic_delete_exact": multi_topic_delete_query == "5日前朗読をした。",
    "multi_topic_delete_write_ok": srv.experience_index.get("朗読") == ["5日前朗読をした"],
    "multi_topic_insufficient": multi_topic_insufficient,
    "multi_time_delete_ack": multi_time_delete_ack == "はい。",
    "multi_time_subject_unknown": multi_time_subject_query == "2020年1月2日の経験はまだ覚えていません。",
    "multi_time_general_exact": multi_time_general_query == "2020年1月2日プラネタリウムを母と見た。",
    "multi_time_delete_write_ok": "素描" not in srv.experience_index and "色彩" not in srv.experience_index,
    "negative_correction_adjunct_mismatch": negative_correction_adjunct_mismatch,
    "negative_correction_time_mismatch": negative_correction_time_mismatch,
    "negative_correction_action_mismatch": negative_correction_action_mismatch,
    "negative_correction_particle_mismatch": negative_correction_particle_mismatch,
    "negative_correction_mismatch_exact": negative_correction_mismatch_query == "7日前コンサートを母と見た。",
    "negative_correction_mismatch_actual": negative_correction_mismatch_query,
    "count_ok": "昨日映画を見ました" not in srv.experience_index.get("__counts__", {}),
    "adjadd_ok": adjadd_ok,
    "adjadd_place_ok": adjadd_place_ok,
    "adjadd_mismatch_safe": adjadd_mismatch_safe,
    "redate_moved": redate_moved,
    "redate_plan_ok": redate_plan_ok,
    "redate_swap_ok": redate_swap_ok,
    "jitsuha_key_ok": jitsuha_key_ok,
    "jitsuha_comp_rejected": jitsuha_comp_rejected,
    "birthday_itsu_ok": "4月1日" in birthday_itsu,
    "birthday_dakke_ok": "4月1日" in birthday_dakke,
    "name_quotative_ok": "チョコ" in name_quotative_query,
    "fact_replace_ack_ok": fact_replace_ack == "はい。",
    "fact_replace_exact": fact_replace_query == "朝顔です。",
    "fact_replace_no_prefix": fact_replace_no_prefix,
    "fact_replace_event_safe": fact_replace_event_safe,
    "fact_replace_generic_exact": fact_replace_generic_query == "博多の街です。",
    "topic_redate_ok": topic_redate_ok,
    "topic_adjadd_ok": topic_adjadd_ok,
    "wodrop_cancel_ok": wodrop_cancel_ok,
    "resched_ok": resched_ok,
    "desire_cancel_ok": desire_cancel_ok,
    "iranai_cancel_ok": iranai_cancel_ok,
    "w417_target_input_wins": w417_target_surface == ["昨日餌を猫にやった"],
    "w417_target_surface_actual": ",".join(w417_target_surface),
    "w417_target_old_empty": "餌" not in w417_target_old,
    "w417_target_old_actual": w417_target_old,
    "w417_target_new_actual": w417_target_new,
    "w417_comp_old_actual": w417_comp_old,
    "w417_comp_new_actual": w417_comp_new,
    "w417_target_new_hit": w417_target_new == "昨日餌を猫にやった。",
    "w417_comp_input_wins": w417_comp_surface == ["3日前紙芝居をばあばと見た"],
    "w417_comp_surface_actual": ",".join(w417_comp_surface),
    "w417_comp_old_no_chess": "紙芝居" not in w417_comp_old,
    "w417_comp_new_hit": w417_comp_new == "3日前紙芝居をばあばと見た。",
    "w417_bare_input_inherits": "先週紙芝居をじいじと見た" in w417_inherit_surface,
    "w417_inherit_actual": ",".join(w417_inherit_surface),
    "w417_mixed_comp_replace_target_inherit": w417_mixed_surface == ["5日前お茶をばあばと花にやった"],
    "w417_place_input_wins": "先々週紙芝居を映画館で見た" in w417_place_surface,
    "w417_place_no_inherited": not any("計測館で" in e and "紙芝居" in e for e in w417_place_surface),
    "w417_place_old_empty": "紙芝居" not in w417_place_old,
    "w419_input_merge_target_kept": "6日前餌をばあばと猫にやった" in w419_target_kept,
    "w419_cat_query_hit": "6日前餌をばあばと猫にやった" in w419_cat,
    "w419_same_particle_replaces": w419_samepart_surface == ["7日前餌を犬にやった"],
    "w419_solo_wholesale": w419_solo_surface == ["8日前時代劇を一人で見た"],
    "w419_target_actual": ",".join(w419_target_kept),
    "w419_samepart_actual": ",".join(w419_samepart_surface),
    "w419_solo_actual": ",".join(w419_solo_surface),
    "w417_place_surface_actual": ",".join(w417_place_surface),
    "w417_mixed_actual": ",".join(w417_mixed_surface),
}
RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
