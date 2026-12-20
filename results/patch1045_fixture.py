from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='#1044 negative movement quantity correction。`2時間否訂台行かなかった`→\n'
fixture='''#1045 movement polarity+quantity simultaneous correction。positive movement targetへの
# `いや、3時間否極台行かなかった` を quantity+polarity replacementへ。否極台は insertion 前 grep 0。
import copy as _copy1045
game1045_saved_index = _copy1045.deepcopy(dict(srv.experience_index))
game1045_saved_knowledge = _copy1045.deepcopy(dict(srv.knowledge_index))

def game1045_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

game1045_reset()
post("昨日2時間否極台行った")
game1045_duration_ack = post("いや、3時間否極台行かなかった")
game1045_duration_exact = post("昨日3時間否極台行かなかった？")
game1045_duration_old_positive = post("昨日2時間否極台行った？")
game1045_duration_recall = post("否極台の経験は？")
game1045_duration_state = srv.experience_index.get("否極台") == ["昨日3時間否極台に行かなかった"] and len(srv.experience_index.get("__order__", [])) == 1
game1045_reset()
post("昨日2時間否極台行った")
game1045_explicit_ack = post("いや、昨日3時間否極台に行かなかった")
game1045_explicit_state = srv.experience_index.get("否極台") == ["昨日3時間否極台に行かなかった"]
game1045_reset()
post("昨日20メートル否極台行った")
game1045_length_ack = post("いや、30メートル否極台行かなかった")
game1045_length_state = srv.experience_index.get("否極台") == ["昨日30メートル否極台に行かなかった"]
game1045_reset()
post("昨日二時間否極台行った")
game1045_notation_ack = post("いや、３時間否極台行かなかった")
game1045_notation_state = srv.experience_index.get("否極台") == ["昨日３時間否極台に行かなかった"]
game1045_reset()
post("昨日2時間否極台行きました")
game1045_polite_old_ack = post("いや、3時間否極台行かなかった")
game1045_polite_old_state = srv.experience_index.get("否極台") == ["昨日3時間否極台に行かなかった"]
game1045_reset()
post("昨日2時間否極台行った")
game1045_polite_input_ack = post("いや、3時間否極台行きませんでした")
game1045_polite_input_state = srv.experience_index.get("否極台") == ["昨日3時間否極台に行きませんでした"]
game1045_reset()
post("昨日母と2時間否極台行った")
game1045_adjunct_same_ack = post("いや、母と3時間否極台行かなかった")
game1045_adjunct_same_state = srv.experience_index.get("否極台") == ["昨日母と3時間否極台に行かなかった"]
game1045_reset()
post("昨日母と2時間否極台行った")
game1045_adjunct_drop_ack = post("いや、3時間否極台行かなかった")
game1045_adjunct_drop_state = srv.experience_index.get("否極台") == ["昨日母と3時間否極台に行かなかった"]
game1045_reset()
post("昨日母と2時間否極台行った")
game1045_adjunct_wrong_ack = post("いや、父と3時間否極台行かなかった")
game1045_adjunct_wrong_state = srv.experience_index.get("否極台") == ["昨日母と2時間否極台に行った"]
game1045_reset()
post("昨日2時間否極台へ行った")
game1045_he_ack = post("いや、3時間否極台へ行かなかった")
game1045_he_state = srv.experience_index.get("否極台") == ["昨日3時間否極台へ行かなかった"]
game1045_reset()
post("昨日2時間否極台に行った")
game1045_particle_mismatch_ack = post("いや、3時間否極台へ行かなかった")
game1045_particle_mismatch_state = srv.experience_index.get("否極台") == ["昨日2時間否極台に行った"]
game1045_reset()
post("昨日2時間否極台行った")
game1045_cross_type_ack = post("いや、30メートル否極台行かなかった")
game1045_cross_type_state = srv.experience_index.get("否極台") == ["昨日2時間否極台に行った"]
game1045_reset()
post("昨日否極台行った")
game1045_add_quantity_ack = post("いや、3時間否極台行かなかった")
game1045_add_quantity_state = srv.experience_index.get("否極台") == ["昨日否極台に行った"]
game1045_reset()
post("昨日2時間否極台行った")
game1045_time_mismatch_ack = post("いや、おととい3時間否極台行かなかった")
game1045_time_mismatch_state = srv.experience_index.get("否極台") == ["昨日2時間否極台に行った"]
game1045_reset()
post("昨日2時間否極台行った")
game1045_count_ack = post("いや、3回否極台行かなかった")
game1045_count_state = srv.experience_index.get("否極台") == ["昨日2時間否極台に行った"]
game1045_reset()
post("昨日2時間否極台行った")
game1045_malformed_ack = post("いや、十十時間否極台行かなかった")
game1045_malformed_state = srv.experience_index.get("否極台") == ["昨日2時間否極台に行った"]
game1045_reset()
post("昨日2時間否極台行った")
game1045_same_quantity_ack = post("いや、2時間否極台行かなかった")
game1045_same_quantity_state = srv.experience_index.get("否極台") == ["昨日2時間否極台に行かなかった"]
game1045_reset()
srv.experience_index.update(game1045_saved_index)
srv.knowledge_index.update(game1045_saved_knowledge)
game1045_ok = (
    game1045_duration_state and game1045_explicit_state and game1045_length_state and game1045_notation_state and game1045_polite_old_state and game1045_polite_input_state and game1045_adjunct_same_state and game1045_adjunct_drop_state and game1045_adjunct_wrong_state
    and game1045_he_state and game1045_particle_mismatch_state and game1045_cross_type_state and game1045_add_quantity_state and game1045_time_mismatch_state and game1045_count_state and game1045_malformed_state and game1045_same_quantity_state
    and game1045_duration_ack == "はい。" and game1045_duration_exact == "昨日3時間否極台に行かなかった。" and game1045_duration_old_positive.startswith("すみません") and game1045_duration_recall == "昨日3時間否極台に行かなかった。"
    and game1045_explicit_ack == "はい。" and game1045_length_ack == "はい。" and game1045_notation_ack == "はい。" and game1045_polite_old_ack == "はい。" and game1045_polite_input_ack == "はい。" and game1045_adjunct_same_ack == "はい。" and game1045_adjunct_drop_ack == "はい。" and game1045_he_ack == "はい。" and game1045_same_quantity_ack == "はい。"
    and game1045_adjunct_wrong_ack.startswith("すみません") and game1045_particle_mismatch_ack.startswith("すみません") and game1045_cross_type_ack.startswith("すみません") and game1045_add_quantity_ack.startswith("すみません") and game1045_time_mismatch_ack.startswith("すみません") and game1045_count_ack.startswith("すみません") and game1045_malformed_ack.startswith("すみません")
)
print("game1045_movement_polarity_quantity_correction_ok:", game1045_ok)

'''
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
old='''    "game1044_negative_movement_quantity_correction_ok": game1044_ok,
'''
new='''    "game1045_movement_polarity_quantity_correction_ok": game1045_ok,
    "game1044_negative_movement_quantity_correction_ok": game1044_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture inserted')
