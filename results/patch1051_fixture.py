from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='#1050 object negative duration correction。negative target の quantity retuneと\n'
fixture='''#1051 positive object polarity+quantity simultaneous correction。positive object duration
# targetを negative duration correction inputで polarity+quantity replacementへ。短篇映画は insertion 前 grep 0。
import copy as _copy1051
game1051_saved_index = _copy1051.deepcopy(dict(srv.experience_index))
game1051_saved_knowledge = _copy1051.deepcopy(dict(srv.knowledge_index))

def game1051_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

def game1051_correct(base, correction):
    game1051_reset()
    post(base)
    return post(correction)

game1051_base = "昨日2時間短篇映画を見た"
game1051_reset()
post(game1051_base)
game1051_full_ack = post("いや、3時間見なかった")
game1051_full_negative = post("昨日短篇映画を3時間見なかった？")
game1051_full_positive = post("昨日短篇映画を3時間見た？")
game1051_full_old = post("昨日短篇映画を2時間見た？")
game1051_full_recall = post("短篇映画の経験は？")
game1051_full_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を3時間見なかった"]
game1051_explicit_ack = game1051_correct(game1051_base, "いや、3時間短篇映画を見なかった")
game1051_explicit_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を3時間見なかった"]
game1051_canonical_ack = game1051_correct(game1051_base, "いや、短篇映画を3時間見なかった")
game1051_canonical_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を3時間見なかった"]
game1051_explicit_time_ack = game1051_correct(game1051_base, "いや、昨日3時間見なかった")
game1051_explicit_time_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を3時間見なかった"]
game1051_wrong_time_ack = game1051_correct(game1051_base, "いや、おととい3時間見なかった")
game1051_wrong_time_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を2時間見た"]
game1051_same_quantity_ack = game1051_correct(game1051_base, "いや、2時間見なかった")
game1051_same_quantity_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を2時間見なかった"]
game1051_bare_quantity_ack = game1051_correct(game1051_base, "いや、3時間だけ")
game1051_bare_quantity_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を3時間見た"]
game1051_minutes_ack = game1051_correct(game1051_base, "いや、30分見なかった")
game1051_minutes_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を30分見なかった"]
game1051_notation_ack = game1051_correct(game1051_base, "いや、３時間見なかった")
game1051_notation_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を３時間見なかった"]
game1051_polite_input_ack = game1051_correct(game1051_base, "いや、3時間見ませんでした")
game1051_polite_input_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を3時間見ませんでした"]
game1051_polite_target_ack = game1051_correct("昨日2時間短篇映画を見ました", "いや、3時間見なかった")
game1051_polite_target_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を3時間見なかった"]
game1051_adjunct_base = "昨日母と2時間短篇映画を見た"
game1051_adjunct_same_ack = game1051_correct(game1051_adjunct_base, "いや、母と3時間見なかった")
game1051_adjunct_same_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を母と3時間見なかった"]
game1051_adjunct_explicit_ack = game1051_correct(game1051_adjunct_base, "いや、短篇映画を母と3時間見なかった")
game1051_adjunct_explicit_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を母と3時間見なかった"]
game1051_adjunct_drop_ack = game1051_correct(game1051_adjunct_base, "いや、3時間見なかった")
game1051_adjunct_drop_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を母と3時間見なかった"]
game1051_adjunct_wrong_ack = game1051_correct(game1051_adjunct_base, "いや、父と3時間見なかった")
game1051_adjunct_wrong_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を母と2時間見た"]
game1051_clock_ack = game1051_correct("昨日10時に母と2時間短篇映画を見た", "いや、3時間見なかった")
game1051_clock_state = srv.experience_index.get("短篇映画") == ["昨日10時に短篇映画を母と3時間見なかった"]
game1051_wrong_object_ack = game1051_correct(game1051_base, "いや、3時間立体映画を見なかった")
game1051_wrong_object_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を2時間見た"] and "立体映画" not in srv.experience_index
game1051_wrong_action_ack = game1051_correct(game1051_base, "いや、3時間売らなかった")
game1051_wrong_action_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を2時間見た"]
game1051_length_ack = game1051_correct(game1051_base, "いや、30メートル見なかった")
game1051_length_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を2時間見た"]
game1051_count_ack = game1051_correct(game1051_base, "いや、3回見なかった")
game1051_count_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を2時間見た"]
game1051_malformed_ack = game1051_correct(game1051_base, "いや、十十時間見なかった")
game1051_malformed_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を2時間見た"]
game1051_future_ack = game1051_correct("明日2時間短篇映画を見る予定", "いや、3時間見なかった")
game1051_future_state = srv.experience_index.get("短篇映画") == ["明日短篇映画を2時間見る予定"]
game1051_addition_ack = game1051_correct("昨日短篇映画を見た", "いや、3時間見なかった")
game1051_addition_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を見た"]
game1051_ha_ack = game1051_correct("昨日短篇映画は2時間見た", "いや、3時間見なかった")
game1051_ha_state = srv.experience_index.get("短篇映画") == ["昨日短篇映画を3時間見なかった"]
game1051_reset()
srv.experience_index.update(game1051_saved_index)
srv.knowledge_index.update(game1051_saved_knowledge)
game1051_parse_ok = all((
    srv.positive_duration_quantity_object_event_parts("短篇映画", "昨日短篇映画を母と2時間見た") == (("母と", "2時間見た"), "2時間", "母と", "見た"),
    srv.positive_duration_quantity_object_event_parts("短篇映画", "昨日短篇映画を2時間見なかった") is None,
    srv.positive_duration_quantity_object_event_parts("短篇映画", "明日短篇映画を2時間見る予定") is None,
    srv.quantity_corrected_object_event("短篇映画", "昨日10時に短篇映画を母と2時間見た", "母と", "3時間", "見なかった") == "昨日10時に短篇映画を母と3時間見なかった",
))
game1051_ok = (
    game1051_full_state and game1051_explicit_state and game1051_canonical_state and game1051_explicit_time_state and game1051_wrong_time_state and game1051_same_quantity_state and game1051_bare_quantity_state and game1051_minutes_state and game1051_notation_state and game1051_polite_input_state and game1051_polite_target_state
    and game1051_adjunct_same_state and game1051_adjunct_explicit_state and game1051_adjunct_drop_state and game1051_adjunct_wrong_state and game1051_clock_state and game1051_wrong_object_state and game1051_wrong_action_state and game1051_length_state and game1051_count_state and game1051_malformed_state and game1051_future_state and game1051_addition_state and game1051_ha_state and game1051_parse_ok
    and game1051_full_ack == "はい。" and game1051_full_negative == "昨日短篇映画を3時間見なかった。" and game1051_full_positive == "昨日短篇映画を3時間見なかった。" and game1051_full_old.startswith("すみません") and game1051_full_recall == "昨日短篇映画を3時間見なかった。"
    and game1051_explicit_ack == "はい。" and game1051_canonical_ack == "はい。" and game1051_explicit_time_ack == "はい。" and game1051_same_quantity_ack == "はい。" and game1051_bare_quantity_ack == "はい。" and game1051_minutes_ack == "はい。" and game1051_notation_ack == "はい。" and game1051_polite_input_ack == "はい。" and game1051_polite_target_ack == "はい。"
    and game1051_wrong_time_ack.startswith("すみません") and game1051_adjunct_wrong_ack.startswith("すみません") and game1051_wrong_object_ack.startswith("すみません") and game1051_wrong_action_ack.startswith("すみません") and game1051_length_ack.startswith("すみません") and game1051_count_ack.startswith("すみません") and game1051_malformed_ack.startswith("すみません") and game1051_future_ack.startswith("すみません") and game1051_addition_ack.startswith("すみません") and game1051_clock_ack == "はい。" and game1051_adjunct_same_ack == "はい。" and game1051_adjunct_explicit_ack == "はい。" and game1051_adjunct_drop_ack == "はい。" and game1051_ha_ack == "はい。"
)
print("game1051_positive_object_polarity_quantity_correction_ok:", game1051_ok)

'''
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
old='''game1050_positive_target_state = srv.experience_index.get("記録映画") == ["昨日記録映画を2時間見た"]'''
new='''game1050_positive_target_state = srv.experience_index.get("記録映画") == ["昨日記録映画を3時間見なかった"]'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''and game1050_inverse_wrong_action_ack.startswith("すみません") and game1050_positive_target_ack.startswith("すみません")'''
new='''and game1050_inverse_wrong_action_ack.startswith("すみません") and game1050_positive_target_ack == "はい。"'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    "game1050_object_negative_duration_correction_ok": game1050_ok,
'''
new='''    "game1051_positive_object_polarity_quantity_correction_ok": game1051_ok,
    "game1050_object_negative_duration_correction_ok": game1050_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture1051 inserted')
