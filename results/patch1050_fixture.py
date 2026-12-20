from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='#1049 object negative duration exact scope。`2時間立体映画を見なかった` を exact\n'
fixture='''#1050 object negative duration correction。negative target の quantity retuneと
# positive inverseを conservative replacementへ。記録映画は insertion 前 grep 0。
import copy as _copy1050
game1050_saved_index = _copy1050.deepcopy(dict(srv.experience_index))
game1050_saved_knowledge = _copy1050.deepcopy(dict(srv.knowledge_index))

def game1050_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

def game1050_correct(base, correction):
    game1050_reset()
    post(base)
    return post(correction)

game1050_base = "昨日2時間記録映画を見なかった"
game1050_reset()
post(game1050_base)
game1050_full_ack = post("いや、3時間見なかった")
game1050_full_new = post("昨日記録映画を3時間見なかった？")
game1050_full_old = post("昨日記録映画を2時間見なかった？")
game1050_full_recall = post("記録映画の経験は？")
game1050_full_state = srv.experience_index.get("記録映画") == ["昨日記録映画を3時間見なかった"]
game1050_explicit_ack = game1050_correct(game1050_base, "いや、3時間記録映画を見なかった")
game1050_explicit_state = srv.experience_index.get("記録映画") == ["昨日記録映画を3時間見なかった"]
game1050_canonical_ack = game1050_correct(game1050_base, "いや、記録映画を3時間見なかった")
game1050_canonical_state = srv.experience_index.get("記録映画") == ["昨日記録映画を3時間見なかった"]
game1050_bare_ack = game1050_correct(game1050_base, "いや、3時間だけ")
game1050_bare_state = srv.experience_index.get("記録映画") == ["昨日記録映画を3時間見なかった"]
game1050_bare_past_ack = game1050_correct(game1050_base, "いや、3時間だった")
game1050_bare_past_state = srv.experience_index.get("記録映画") == ["昨日記録映画を3時間見なかった"]
game1050_explicit_time_ack = game1050_correct(game1050_base, "いや、昨日3時間見なかった")
game1050_explicit_time_state = srv.experience_index.get("記録映画") == ["昨日記録映画を3時間見なかった"]
game1050_wrong_time_ack = game1050_correct(game1050_base, "いや、おととい3時間見なかった")
game1050_wrong_time_state = srv.experience_index.get("記録映画") == ["昨日記録映画を2時間見なかった"]
game1050_same_quantity_ack = game1050_correct(game1050_base, "いや、2時間見なかった")
game1050_same_quantity_state = srv.experience_index.get("記録映画") == ["昨日記録映画を2時間見なかった"]
game1050_minutes_ack = game1050_correct(game1050_base, "いや、30分見なかった")
game1050_minutes_state = srv.experience_index.get("記録映画") == ["昨日記録映画を30分見なかった"]
game1050_notation_ack = game1050_correct(game1050_base, "いや、３時間見なかった")
game1050_notation_state = srv.experience_index.get("記録映画") == ["昨日記録映画を３時間見なかった"]
game1050_polite_input_ack = game1050_correct(game1050_base, "いや、3時間見ませんでした")
game1050_polite_input_state = srv.experience_index.get("記録映画") == ["昨日記録映画を3時間見なかった"]
game1050_polite_target_ack = game1050_correct("昨日2時間記録映画を見ませんでした", "いや、3時間見なかった")
game1050_polite_target_state = srv.experience_index.get("記録映画") == ["昨日記録映画を3時間見ませんでした"]
game1050_adjunct_base = "昨日母と2時間記録映画を見なかった"
game1050_adjunct_same_ack = game1050_correct(game1050_adjunct_base, "いや、母と3時間見なかった")
game1050_adjunct_same_state = srv.experience_index.get("記録映画") == ["昨日記録映画を母と3時間見なかった"]
game1050_adjunct_drop_ack = game1050_correct(game1050_adjunct_base, "いや、3時間見なかった")
game1050_adjunct_drop_state = srv.experience_index.get("記録映画") == ["昨日記録映画を母と3時間見なかった"]
game1050_adjunct_wrong_ack = game1050_correct(game1050_adjunct_base, "いや、父と3時間見なかった")
game1050_adjunct_wrong_state = srv.experience_index.get("記録映画") == ["昨日記録映画を母と2時間見なかった"]
game1050_length_ack = game1050_correct(game1050_base, "いや、30メートル見なかった")
game1050_length_state = srv.experience_index.get("記録映画") == ["昨日記録映画を2時間見なかった"]
game1050_count_ack = game1050_correct(game1050_base, "いや、3回見なかった")
game1050_count_state = srv.experience_index.get("記録映画") == ["昨日記録映画を2時間見なかった"]
game1050_malformed_ack = game1050_correct(game1050_base, "いや、十十時間見なかった")
game1050_malformed_state = srv.experience_index.get("記録映画") == ["昨日記録映画を2時間見なかった"]
game1050_wrong_action_ack = game1050_correct(game1050_base, "いや、3時間売らなかった")
game1050_wrong_action_state = srv.experience_index.get("記録映画") == ["昨日記録映画を2時間見なかった"]
game1050_clock_negative_ack = game1050_correct("昨日10時に2時間記録映画を見なかった", "いや、3時間見なかった")
game1050_clock_negative_state = srv.experience_index.get("記録映画") == ["昨日10時に記録映画を3時間見なかった"]
game1050_reset()
post(game1050_base)
game1050_inverse_ack = post("いや、3時間見た")
game1050_inverse_positive = post("昨日記録映画を3時間見た？")
game1050_inverse_negative = post("昨日記録映画を3時間見なかった？")
game1050_inverse_old = post("昨日記録映画を2時間見なかった？")
game1050_inverse_state = srv.experience_index.get("記録映画") == ["昨日記録映画を3時間見た"]
game1050_inverse_explicit_ack = game1050_correct(game1050_base, "いや、3時間記録映画を見た")
game1050_inverse_explicit_state = srv.experience_index.get("記録映画") == ["昨日記録映画を3時間見た"]
game1050_inverse_canonical_ack = game1050_correct(game1050_base, "いや、記録映画を3時間見た")
game1050_inverse_canonical_state = srv.experience_index.get("記録映画") == ["昨日記録映画を3時間見た"]
game1050_inverse_same_ack = game1050_correct(game1050_base, "いや、2時間見た")
game1050_inverse_same_state = srv.experience_index.get("記録映画") == ["昨日記録映画を2時間見た"]
game1050_inverse_polite_ack = game1050_correct(game1050_base, "いや、3時間見ました")
game1050_inverse_polite_state = srv.experience_index.get("記録映画") == ["昨日記録映画を3時間見ました"]
game1050_inverse_notation_ack = game1050_correct(game1050_base, "いや、３時間見た")
game1050_inverse_notation_state = srv.experience_index.get("記録映画") == ["昨日記録映画を３時間見た"]
game1050_inverse_minutes_ack = game1050_correct(game1050_base, "いや、30分見た")
game1050_inverse_minutes_state = srv.experience_index.get("記録映画") == ["昨日記録映画を30分見た"]
game1050_inverse_time_ack = game1050_correct(game1050_base, "いや、昨日3時間見た")
game1050_inverse_time_state = srv.experience_index.get("記録映画") == ["昨日記録映画を3時間見た"]
game1050_inverse_wrong_time_ack = game1050_correct(game1050_base, "いや、おととい3時間見た")
game1050_inverse_wrong_time_state = srv.experience_index.get("記録映画") == ["昨日記録映画を2時間見なかった"] and "見" not in srv.experience_index
game1050_inverse_adjunct_same_ack = game1050_correct(game1050_adjunct_base, "いや、母と3時間見た")
game1050_inverse_adjunct_same_state = srv.experience_index.get("記録映画") == ["昨日記録映画を母と3時間見た"]
game1050_inverse_adjunct_drop_ack = game1050_correct(game1050_adjunct_base, "いや、3時間見た")
game1050_inverse_adjunct_drop_state = srv.experience_index.get("記録映画") == ["昨日記録映画を母と3時間見た"]
game1050_inverse_adjunct_wrong_ack = game1050_correct(game1050_adjunct_base, "いや、父と3時間見た")
game1050_inverse_adjunct_wrong_state = srv.experience_index.get("記録映画") == ["昨日記録映画を母と2時間見なかった"] and "見" not in srv.experience_index
game1050_inverse_length_ack = game1050_correct(game1050_base, "いや、30メートル見た")
game1050_inverse_length_state = srv.experience_index.get("記録映画") == ["昨日記録映画を2時間見なかった"] and "見" not in srv.experience_index
game1050_inverse_count_ack = game1050_correct(game1050_base, "いや、3回見た")
game1050_inverse_count_state = srv.experience_index.get("記録映画") == ["昨日記録映画を2時間見なかった"] and "見" not in srv.experience_index
game1050_inverse_malformed_ack = game1050_correct(game1050_base, "いや、十十時間見た")
game1050_inverse_malformed_state = srv.experience_index.get("記録映画") == ["昨日記録映画を2時間見なかった"] and "見" not in srv.experience_index
game1050_inverse_wrong_action_ack = game1050_correct(game1050_base, "いや、3時間記録映画を売った")
game1050_inverse_wrong_action_state = srv.experience_index.get("記録映画") == ["昨日記録映画を2時間見なかった"]
game1050_clock_inverse_ack = game1050_correct("昨日10時に2時間記録映画を見なかった", "いや、3時間見た")
game1050_clock_inverse_state = srv.experience_index.get("記録映画") == ["昨日10時に記録映画を3時間見た"]
game1050_positive_target_ack = game1050_correct("昨日2時間記録映画を見た", "いや、3時間記録映画を見なかった")
game1050_positive_target_state = srv.experience_index.get("記録映画") == ["昨日記録映画を2時間見た"]
game1050_reset()
srv.experience_index.update(game1050_saved_index)
srv.knowledge_index.update(game1050_saved_knowledge)
game1050_parse_ok = all((
    srv.duration_quantity_object_event_parts("記録映画", "昨日記録映画を母と2時間見なかった") == (("母と", "2時間見なかった"), "2時間", "母と", "見なかった"),
    srv.negative_duration_quantity_object_event_parts("記録映画", "昨日記録映画を2時間見た") is None,
    srv.negative_duration_quantity_object_event_parts("記録映画", "明日記録映画を2時間見る予定") is None,
    srv.quantity_correction_input_parts("記録映画", "記録映画を3時間見た") == ("3時間", "", "見た"),
    srv.quantity_correction_input_parts("見", "3時間見た") == ("3時間", "", "見た"),
    srv.quantity_corrected_object_event("記録映画", "昨日10時に記録映画を母と2時間見なかった", "母と", "3時間", "見た") == "昨日10時に記録映画を母と3時間見た",
))
game1050_ok = (
    game1050_full_state and game1050_explicit_state and game1050_canonical_state and game1050_bare_state and game1050_bare_past_state and game1050_explicit_time_state and game1050_wrong_time_state and game1050_same_quantity_state and game1050_minutes_state and game1050_notation_state and game1050_polite_input_state and game1050_polite_target_state
    and game1050_adjunct_same_state and game1050_adjunct_drop_state and game1050_adjunct_wrong_state and game1050_length_state and game1050_count_state and game1050_malformed_state and game1050_wrong_action_state and game1050_clock_negative_state
    and game1050_inverse_state and game1050_inverse_explicit_state and game1050_inverse_canonical_state and game1050_inverse_same_state and game1050_inverse_polite_state and game1050_inverse_notation_state and game1050_inverse_minutes_state and game1050_inverse_time_state and game1050_inverse_wrong_time_state
    and game1050_inverse_adjunct_same_state and game1050_inverse_adjunct_drop_state and game1050_inverse_adjunct_wrong_state and game1050_inverse_length_state and game1050_inverse_count_state and game1050_inverse_malformed_state and game1050_inverse_wrong_action_state and game1050_clock_inverse_state and game1050_positive_target_state and game1050_parse_ok
    and game1050_full_ack == "はい。" and game1050_full_new == "昨日記録映画を3時間見なかった。" and game1050_full_old.startswith("すみません") and game1050_full_recall == "昨日記録映画を3時間見なかった。"
    and game1050_explicit_ack == "はい。" and game1050_canonical_ack == "はい。" and game1050_bare_ack == "はい。" and game1050_bare_past_ack == "はい。" and game1050_explicit_time_ack == "はい。" and game1050_minutes_ack == "はい。" and game1050_notation_ack == "はい。" and game1050_polite_input_ack == "はい。" and game1050_polite_target_ack == "はい。"
    and game1050_wrong_time_ack.startswith("すみません") and game1050_same_quantity_ack.startswith("すみません") and game1050_length_ack.startswith("すみません") and game1050_count_ack.startswith("すみません") and game1050_malformed_ack.startswith("すみません") and game1050_wrong_action_ack.startswith("すみません") and game1050_adjunct_wrong_ack.startswith("すみません") and game1050_clock_negative_ack == "はい。"
    and game1050_inverse_ack == "はい。" and game1050_inverse_positive == "昨日記録映画を3時間見た。" and game1050_inverse_negative == "昨日記録映画を3時間見た。" and game1050_inverse_old.startswith("すみません")
    and game1050_inverse_explicit_ack == "はい。" and game1050_inverse_canonical_ack == "はい。" and game1050_inverse_same_ack == "はい。" and game1050_inverse_polite_ack == "はい。" and game1050_inverse_notation_ack == "はい。" and game1050_inverse_minutes_ack == "はい。" and game1050_inverse_time_ack == "はい。" and game1050_inverse_adjunct_same_ack == "はい。" and game1050_inverse_adjunct_drop_ack == "はい。" and game1050_clock_inverse_ack == "はい。"
    and game1050_inverse_wrong_time_ack.startswith("すみません") and game1050_inverse_adjunct_wrong_ack.startswith("すみません") and game1050_inverse_length_ack.startswith("すみません") and game1050_inverse_count_ack.startswith("すみません") and game1050_inverse_malformed_ack.startswith("すみません") and game1050_inverse_wrong_action_ack.startswith("すみません") and game1050_positive_target_ack.startswith("すみません")
)
print("game1050_object_negative_duration_correction_ok:", game1050_ok)

'''
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
old='''    "game1049_object_negative_duration_ok": game1049_ok,
'''
new='''    "game1050_object_negative_duration_correction_ok": game1050_ok,
    "game1049_object_negative_duration_ok": game1049_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture1050 inserted')
