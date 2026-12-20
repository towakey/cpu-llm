from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='#1043 negative duration movement。`2時間否測台行かなかった` を exact negative scope\n'
fixture='''#1044 negative movement quantity correction。`2時間否訂台行かなかった`→
# `いや、3時間否訂台行かなかった` を independent writeではなく target replacementへ。
# 否訂台は insertion 前 grep 0。
import copy as _copy1044
game1044_saved_index = _copy1044.deepcopy(dict(srv.experience_index))
game1044_saved_knowledge = _copy1044.deepcopy(dict(srv.knowledge_index))

def game1044_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

game1044_reset()
post("昨日2時間否訂台行かなかった")
game1044_duration_ack = post("いや、3時間否訂台行かなかった")
game1044_duration_exact = post("昨日3時間否訂台行かなかった？")
game1044_duration_old = post("昨日2時間否訂台行かなかった？")
game1044_duration_recall = post("否訂台の経験は？")
game1044_duration_state = srv.experience_index.get("否訂台") == ["昨日3時間否訂台に行かなかった"] and len(srv.experience_index.get("__order__", [])) == 1
game1044_reset()
post("昨日2時間否訂台行かなかった")
game1044_explicit_ack = post("いや、昨日3時間否訂台に行かなかった")
game1044_explicit_state = srv.experience_index.get("否訂台") == ["昨日3時間否訂台に行かなかった"]
game1044_reset()
post("昨日二時間否訂台行かなかった")
game1044_notation_ack = post("いや、３時間否訂台行かなかった")
game1044_notation_state = srv.experience_index.get("否訂台") == ["昨日３時間否訂台に行かなかった"]
game1044_reset()
post("昨日2時間否訂台行きませんでした")
game1044_polite_old_ack = post("いや、3時間否訂台行かなかった")
game1044_polite_old_state = srv.experience_index.get("否訂台") == ["昨日3時間否訂台に行きませんでした"]
game1044_reset()
post("昨日2時間否訂台行かなかった")
game1044_polite_input_ack = post("いや、3時間否訂台行きませんでした")
game1044_polite_input_state = srv.experience_index.get("否訂台") == ["昨日3時間否訂台に行かなかった"]
game1044_reset()
post("昨日母と2時間否訂台行かなかった")
game1044_adjunct_same_ack = post("いや、母と3時間否訂台行かなかった")
game1044_adjunct_same_state = srv.experience_index.get("否訂台") == ["昨日母と3時間否訂台に行かなかった"]
game1044_reset()
post("昨日母と2時間否訂台行かなかった")
game1044_adjunct_drop_ack = post("いや、3時間否訂台行かなかった")
game1044_adjunct_drop_state = srv.experience_index.get("否訂台") == ["昨日母と3時間否訂台に行かなかった"]
game1044_reset()
post("昨日母と2時間否訂台行かなかった")
game1044_adjunct_wrong_ack = post("いや、父と3時間否訂台行かなかった")
game1044_adjunct_wrong_state = srv.experience_index.get("否訂台") == ["昨日母と2時間否訂台に行かなかった"]
game1044_reset()
post("昨日2時間否訂台へ行かなかった")
game1044_he_ack = post("いや、3時間否訂台へ行かなかった")
game1044_he_state = srv.experience_index.get("否訂台") == ["昨日3時間否訂台へ行かなかった"]
game1044_reset()
post("昨日2時間否訂台に行かなかった")
game1044_particle_mismatch_ack = post("いや、3時間否訂台へ行かなかった")
game1044_particle_mismatch_state = srv.experience_index.get("否訂台") == ["昨日2時間否訂台に行かなかった"]
game1044_reset()
post("昨日20メートル否訂台行かなかった")
game1044_length_ack = post("いや、30メートル否訂台行かなかった")
game1044_length_state = srv.experience_index.get("否訂台") == ["昨日30メートル否訂台に行かなかった"]
game1044_reset()
post("昨日2時間否訂台行かなかった")
game1044_cross_type_ack = post("いや、30メートル否訂台行かなかった")
game1044_cross_type_state = srv.experience_index.get("否訂台") == ["昨日2時間否訂台に行かなかった"]
game1044_reset()
post("昨日否訂台行かなかった")
game1044_add_quantity_ack = post("いや、3時間否訂台行かなかった")
game1044_add_quantity_state = srv.experience_index.get("否訂台") == ["昨日否訂台に行かなかった"]
game1044_reset()
post("昨日2時間否訂台行かなかった")
game1044_time_mismatch_ack = post("いや、おととい3時間否訂台行かなかった")
game1044_time_mismatch_state = srv.experience_index.get("否訂台") == ["昨日2時間否訂台に行かなかった"]
game1044_reset()
post("昨日2時間否訂台行かなかった")
game1044_same_quantity_ack = post("いや、2時間否訂台行かなかった")
game1044_same_quantity_state = srv.experience_index.get("否訂台") == ["昨日2時間否訂台に行かなかった"]
game1044_reset()
post("昨日2時間否訂台行かなかった")
game1044_count_ack = post("いや、3回否訂台行かなかった")
game1044_count_state = srv.experience_index.get("否訂台") == ["昨日2時間否訂台に行かなかった"]
game1044_reset()
post("昨日2時間否訂台行かなかった")
game1044_malformed_ack = post("いや、十十時間否訂台行かなかった")
game1044_malformed_state = srv.experience_index.get("否訂台") == ["昨日2時間否訂台に行かなかった"]
game1044_reset()
post("昨日2時間否訂台行った")
game1044_positive_same_ack = post("いや、2時間否訂台行かなかった")
game1044_positive_same_state = srv.experience_index.get("否訂台") == ["昨日2時間否訂台に行かなかった"]
game1044_reset()
post("昨日2時間否訂台行った")
game1044_positive_quantity_ack = post("いや、3時間否訂台行かなかった")
game1044_positive_quantity_state = srv.experience_index.get("否訂台") == ["昨日2時間否訂台に行った"]
game1044_reset()
srv.experience_index.update(game1044_saved_index)
srv.knowledge_index.update(game1044_saved_knowledge)
game1044_ok = (
    game1044_duration_state and game1044_explicit_state and game1044_notation_state and game1044_polite_old_state and game1044_polite_input_state and game1044_adjunct_same_state and game1044_adjunct_drop_state and game1044_adjunct_wrong_state
    and game1044_he_state and game1044_particle_mismatch_state and game1044_length_state and game1044_cross_type_state and game1044_add_quantity_state and game1044_time_mismatch_state and game1044_same_quantity_state and game1044_count_state and game1044_malformed_state and game1044_positive_same_state and game1044_positive_quantity_state
    and game1044_duration_ack == "はい。" and game1044_duration_exact == "昨日3時間否訂台に行かなかった。" and game1044_duration_old.startswith("すみません") and game1044_duration_recall == "昨日3時間否訂台に行かなかった。"
    and game1044_explicit_ack == "はい。" and game1044_notation_ack == "はい。" and game1044_polite_old_ack == "はい。" and game1044_polite_input_ack == "はい。" and game1044_adjunct_same_ack == "はい。" and game1044_adjunct_drop_ack == "はい。" and game1044_he_ack == "はい。" and game1044_length_ack == "はい。" and game1044_positive_same_ack == "はい。"
    and game1044_adjunct_wrong_ack.startswith("すみません") and game1044_particle_mismatch_ack.startswith("すみません") and game1044_cross_type_ack.startswith("すみません") and game1044_add_quantity_ack.startswith("すみません") and game1044_time_mismatch_ack.startswith("すみません") and game1044_same_quantity_ack.startswith("すみません") and game1044_count_ack.startswith("すみません") and game1044_malformed_ack.startswith("すみません") and game1044_positive_quantity_ack.startswith("すみません")
)
print("game1044_negative_movement_quantity_correction_ok:", game1044_ok)

'''
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
old='''    "game1043_negative_duration_movement_ok": game1043_ok,
'''
new='''    "game1044_negative_movement_quantity_correction_ok": game1044_ok,
    "game1043_negative_duration_movement_ok": game1043_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture inserted')
