from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='#1046 negative duration intransitive exact scope。`2時間困らなかった` を exact\n'
fixture='''#1047 negative duration intransitive correction。`2時間困らなかった`→
# `いや、3時間困らなかった`/bare quantity correctionを target replacementへ。
# 困りは fixed-stem exception（#1046と同じ stem、deepcopy isolationで競合を避ける）。
import copy as _copy1047
game1047_saved_index = _copy1047.deepcopy(dict(srv.experience_index))
game1047_saved_knowledge = _copy1047.deepcopy(dict(srv.knowledge_index))

def game1047_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

game1047_reset()
post("昨日2時間困らなかった")
game1047_full_ack = post("いや、3時間困らなかった")
game1047_full_new = post("昨日3時間困らなかった？")
game1047_full_old = post("昨日2時間困らなかった？")
game1047_recall = post("困りの経験は？")
game1047_full_state = srv.experience_index.get("困り") == ["昨日3時間困らなかった"] and len(srv.experience_index.get("__order__", [])) == 1
game1047_reset()
post("昨日2時間困らなかった")
game1047_bare_ack = post("いや、3時間だけ")
game1047_bare_state = srv.experience_index.get("困り") == ["昨日3時間困らなかった"]
game1047_reset()
post("昨日2時間困らなかった")
game1047_bare_past_ack = post("いや、3時間だった")
game1047_bare_past_state = srv.experience_index.get("困り") == ["昨日3時間困らなかった"]
game1047_reset()
post("昨日30分困らなかった")
game1047_minutes_ack = post("いや、1時間困らなかった")
game1047_minutes_state = srv.experience_index.get("困り") == ["昨日1時間困らなかった"]
game1047_reset()
post("昨日二時間困らなかった")
game1047_notation_ack = post("いや、３時間困らなかった")
game1047_notation_state = srv.experience_index.get("困り") == ["昨日３時間困らなかった"]
game1047_reset()
post("昨日2時間困りませんでした")
game1047_polite_old_ack = post("いや、3時間困らなかった")
game1047_polite_old_state = srv.experience_index.get("困り") == ["昨日3時間困りませんでした"]
game1047_reset()
post("昨日2時間困らなかった")
game1047_polite_input_ack = post("いや、3時間困りませんでした")
game1047_polite_input_state = srv.experience_index.get("困り") == ["昨日3時間困らなかった"]
game1047_reset()
post("昨日母と2時間困らなかった")
game1047_adjunct_same_ack = post("いや、母と3時間困らなかった")
game1047_adjunct_same_state = srv.experience_index.get("困り") == ["昨日母と3時間困らなかった"]
game1047_reset()
post("昨日母と2時間困らなかった")
game1047_adjunct_drop_ack = post("いや、3時間困らなかった")
game1047_adjunct_drop_state = srv.experience_index.get("困り") == ["昨日母と3時間困らなかった"]
game1047_reset()
post("昨日母と2時間困らなかった")
game1047_adjunct_wrong_ack = post("いや、父と3時間困らなかった")
game1047_adjunct_wrong_state = srv.experience_index.get("困り") == ["昨日母と2時間困らなかった"]
game1047_reset()
post("昨日2時間困らなかった")
game1047_time_mismatch_ack = post("いや、おととい3時間困らなかった")
game1047_time_mismatch_state = srv.experience_index.get("困り") == ["昨日2時間困らなかった"]
game1047_reset()
post("昨日2時間困らなかった")
game1047_same_quantity_ack = post("いや、2時間困らなかった")
game1047_same_quantity_state = srv.experience_index.get("困り") == ["昨日2時間困らなかった"]
game1047_reset()
post("昨日2時間困らなかった")
game1047_count_ack = post("いや、3回困らなかった")
game1047_count_state = srv.experience_index.get("困り") == ["昨日2時間困らなかった"]
game1047_reset()
post("昨日2時間困らなかった")
game1047_malformed_ack = post("いや、十十時間困らなかった")
game1047_malformed_state = srv.experience_index.get("困り") == ["昨日2時間困らなかった"]
game1047_reset()
post("昨日2時間困らなかった")
game1047_cross_type_ack = post("いや、30メートル困らなかった")
game1047_cross_type_state = srv.experience_index.get("困り") == ["昨日2時間困らなかった"]
game1047_reset()
post("昨日25メートル泳がなかった")
game1047_cross_type_reverse_ack = post("いや、3時間泳がなかった")
game1047_cross_type_reverse_state = srv.experience_index.get("泳ぎ") == ["昨日25メートル泳がなかった"]
game1047_reset()
post("昨日2時間困った")
game1047_positive_same_ack = post("いや、2時間困らなかった")
game1047_positive_same_state = srv.experience_index.get("困り") == ["昨日2時間困らなかった"]
game1047_reset()
post("昨日2時間困った")
game1047_positive_quantity_ack = post("いや、3時間困らなかった")
game1047_positive_quantity_state = srv.experience_index.get("困り") == ["昨日2時間困った"]
game1047_reset()
srv.experience_index.update(game1047_saved_index)
srv.knowledge_index.update(game1047_saved_knowledge)
game1047_parse_ok = all((
    srv.negative_duration_quantity_event_parts("困り", "昨日2時間困らなかった") is not None,
    srv.negative_duration_quantity_event_parts("困り", "昨日25メートル泳がなかった") is None,
    srv.negative_duration_quantity_event_parts("困り", "昨日2時間困った") is None,
))
game1047_ok = (
    game1047_full_state and game1047_bare_state and game1047_bare_past_state and game1047_minutes_state and game1047_notation_state and game1047_polite_old_state and game1047_polite_input_state and game1047_adjunct_same_state and game1047_adjunct_drop_state and game1047_adjunct_wrong_state
    and game1047_time_mismatch_state and game1047_same_quantity_state and game1047_count_state and game1047_malformed_state and game1047_cross_type_state and game1047_cross_type_reverse_state and game1047_positive_same_state and game1047_positive_quantity_state and game1047_parse_ok
    and game1047_full_ack == "はい。" and game1047_full_new == "昨日3時間困らなかった。" and game1047_full_old.startswith("すみません") and game1047_recall == "昨日3時間困らなかった。"
    and game1047_bare_ack == "はい。" and game1047_bare_past_ack == "はい。" and game1047_minutes_ack == "はい。" and game1047_notation_ack == "はい。" and game1047_polite_old_ack == "はい。" and game1047_polite_input_ack == "はい。" and game1047_adjunct_same_ack == "はい。" and game1047_adjunct_drop_ack == "はい。" and game1047_positive_same_ack == "はい。"
    and game1047_adjunct_wrong_ack.startswith("すみません") and game1047_time_mismatch_ack.startswith("すみません") and game1047_same_quantity_ack.startswith("すみません") and game1047_count_ack.startswith("すみません") and game1047_malformed_ack.startswith("すみません") and game1047_cross_type_ack.startswith("すみません") and game1047_cross_type_reverse_ack.startswith("すみません") and game1047_positive_quantity_ack.startswith("すみません")
)
print("game1047_negative_duration_intransitive_correction_ok:", game1047_ok)

'''
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
old='''    "game1046_negative_duration_intransitive_ok": game1046_ok,
'''
new='''    "game1047_negative_duration_intransitive_correction_ok": game1047_ok,
    "game1046_negative_duration_intransitive_ok": game1046_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture inserted')
