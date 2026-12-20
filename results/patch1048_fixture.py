from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='#1047 negative duration intransitive correction。`2時間困らなかった`→\n'
fixture='''#1048 positive intransitive polarity+quantity simultaneous correction。positive duration targetへの
# `いや、3時間困らなかった` を quantity+polarity replacementへ。困りは fixed-stem exception
# （#1046/#1047と同じ stem、deepcopy isolationで競合を避ける）。
import copy as _copy1048
game1048_saved_index = _copy1048.deepcopy(dict(srv.experience_index))
game1048_saved_knowledge = _copy1048.deepcopy(dict(srv.knowledge_index))

def game1048_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

game1048_reset()
post("昨日2時間困った")
game1048_full_ack = post("いや、3時間困らなかった")
game1048_full_new = post("昨日3時間困らなかった？")
game1048_full_old = post("昨日2時間困った？")
game1048_recall = post("困りの経験は？")
game1048_full_state = srv.experience_index.get("困り") == ["昨日3時間困らなかった"] and len(srv.experience_index.get("__order__", [])) == 1
game1048_reset()
post("昨日2時間困った")
game1048_explicit_time_ack = post("いや、昨日3時間困らなかった")
game1048_explicit_time_state = srv.experience_index.get("困り") == ["昨日3時間困らなかった"]
game1048_reset()
post("昨日30分困った")
game1048_minutes_ack = post("いや、1時間困らなかった")
game1048_minutes_state = srv.experience_index.get("困り") == ["昨日1時間困らなかった"]
game1048_reset()
post("昨日二時間困った")
game1048_notation_ack = post("いや、３時間困らなかった")
game1048_notation_state = srv.experience_index.get("困り") == ["昨日３時間困らなかった"]
game1048_reset()
post("昨日2時間困りました")
game1048_polite_old_ack = post("いや、3時間困らなかった")
game1048_polite_old_state = srv.experience_index.get("困り") == ["昨日3時間困らなかった"]
game1048_reset()
post("昨日2時間困った")
game1048_polite_input_ack = post("いや、3時間困りませんでした")
game1048_polite_input_state = srv.experience_index.get("困り") == ["昨日3時間困りませんでした"]
game1048_reset()
post("昨日母と2時間困った")
game1048_adjunct_same_ack = post("いや、母と3時間困らなかった")
game1048_adjunct_same_state = srv.experience_index.get("困り") == ["昨日母と3時間困らなかった"]
game1048_reset()
post("昨日母と2時間困った")
game1048_adjunct_drop_ack = post("いや、3時間困らなかった")
game1048_adjunct_drop_state = srv.experience_index.get("困り") == ["昨日母と3時間困らなかった"]
game1048_reset()
post("昨日母と2時間困った")
game1048_adjunct_wrong_ack = post("いや、父と3時間困らなかった")
game1048_adjunct_wrong_state = srv.experience_index.get("困り") == ["昨日母と2時間困った"]
game1048_reset()
post("昨日2時間困った")
game1048_time_mismatch_ack = post("いや、おととい3時間困らなかった")
game1048_time_mismatch_state = srv.experience_index.get("困り") == ["昨日2時間困った"]
game1048_reset()
post("昨日2時間困った")
game1048_count_ack = post("いや、3回困らなかった")
game1048_count_state = srv.experience_index.get("困り") == ["昨日2時間困った"]
game1048_reset()
post("昨日2時間困った")
game1048_malformed_ack = post("いや、十十時間困らなかった")
game1048_malformed_state = srv.experience_index.get("困り") == ["昨日2時間困った"]
game1048_reset()
post("昨日2時間困った")
game1048_cross_type_ack = post("いや、30メートル困らなかった")
game1048_cross_type_state = srv.experience_index.get("困り") == ["昨日2時間困った"]
game1048_reset()
post("昨日25メートル泳いだ")
game1048_cross_type_reverse_ack = post("いや、3時間泳がなかった")
game1048_cross_type_reverse_state = srv.experience_index.get("泳ぎ") == ["昨日25メートル泳いだ"]
game1048_reset()
post("明日2時間困る予定")
game1048_future_ack = post("いや、3時間困らなかった")
game1048_future_state = srv.experience_index.get("困り") == ["明日2時間困る予定"]
game1048_reset()
post("昨日25メートル泳いだ")
game1048_length_control_ack = post("いや、50メートル泳がなかった")
game1048_length_control_state = srv.experience_index.get("泳ぎ") == ["昨日50メートル泳がなかった"]
game1048_reset()
srv.experience_index.update(game1048_saved_index)
srv.knowledge_index.update(game1048_saved_knowledge)
game1048_parse_ok = all((
    srv.positive_duration_quantity_event_parts("困り", "昨日2時間困った") is not None,
    srv.positive_duration_quantity_event_parts("困り", "昨日2時間困らなかった") is None,
    srv.positive_duration_quantity_event_parts("泳ぎ", "昨日25メートル泳いだ") is None,
    srv.positive_duration_quantity_event_parts("困り", "明日2時間困る予定") is None,
))
game1048_ok = (
    game1048_full_state and game1048_explicit_time_state and game1048_minutes_state and game1048_notation_state and game1048_polite_old_state and game1048_polite_input_state and game1048_adjunct_same_state and game1048_adjunct_drop_state and game1048_adjunct_wrong_state and game1048_time_mismatch_state
    and game1048_count_state and game1048_malformed_state and game1048_cross_type_state and game1048_cross_type_reverse_state and game1048_future_state and game1048_length_control_state and game1048_parse_ok
    and game1048_full_ack == "はい。" and game1048_full_new == "昨日3時間困らなかった。" and game1048_full_old.startswith("すみません") and game1048_recall == "昨日3時間困らなかった。"
    and game1048_explicit_time_ack == "はい。" and game1048_minutes_ack == "はい。" and game1048_notation_ack == "はい。" and game1048_polite_old_ack == "はい。" and game1048_polite_input_ack == "はい。" and game1048_adjunct_same_ack == "はい。" and game1048_adjunct_drop_ack == "はい。" and game1048_length_control_ack == "はい。"
    and game1048_adjunct_wrong_ack.startswith("すみません") and game1048_time_mismatch_ack.startswith("すみません") and game1048_count_ack.startswith("すみません") and game1048_malformed_ack.startswith("すみません") and game1048_cross_type_ack.startswith("すみません") and game1048_cross_type_reverse_ack.startswith("すみません") and game1048_future_ack.startswith("すみません")
)
print("game1048_positive_intransitive_polarity_quantity_correction_ok:", game1048_ok)

'''
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
s=s.replace('game1047_positive_quantity_state = srv.experience_index.get("困り") == ["昨日2時間困った"]','game1047_positive_quantity_state = srv.experience_index.get("困り") == ["昨日3時間困らなかった"]',1)
s=s.replace('game1047_positive_quantity_ack.startswith("すみません")','game1047_positive_quantity_ack == "はい。"',1)
s=s.replace('game1046_positive_quantity_correction_state = srv.experience_index.get("困り") == ["昨日2時間困った"]','game1046_positive_quantity_correction_state = srv.experience_index.get("困り") == ["昨日3時間困らなかった"]',1)
s=s.replace('game1046_positive_quantity_correction_ack.startswith("すみません")','game1046_positive_quantity_correction_ack == "はい。"',1)
old='''    "game1047_negative_duration_intransitive_correction_ok": game1047_ok,
'''
new='''    "game1048_positive_intransitive_polarity_quantity_correction_ok": game1048_ok,
    "game1047_negative_duration_intransitive_correction_ok": game1047_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture inserted')
