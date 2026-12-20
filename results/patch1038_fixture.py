from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='#1037 ni-drop movement length quantity。`20メートル観測塔行った` は quantity+destination が\n'
fixture='''#1038 full-action movement length correction。`いや、25メートル観測台行った` が
# timeless independent write ではなく discourse target の quantity replacement になることを pin。
# malformed correction input は write gate と同じく honest fallback。観測台/測地台は insertion 前 grep 0。
import copy as _copy1038
game1038_saved_index = _copy1038.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("昨日20メートル観測台行った")
game1038_ni_correction_ack = post("いや、25メートル観測台行った")
game1038_ni_recall = post("観測台の経験は？")
game1038_ni_state = srv.experience_index.get("観測台") == ["昨日25メートル観測台に行った"] and len(srv.experience_index.get("__order__", [])) == 1
srv.experience_index.clear()
post("昨日二十メートル観測台行った")
game1038_kanji_correction_ack = post("いや、25メートル観測台行った")
game1038_kanji_recall = post("観測台の経験は？")
game1038_kanji_state = srv.experience_index.get("観測台") == ["昨日25メートル観測台に行った"] and len(srv.experience_index.get("__order__", [])) == 1
srv.experience_index.clear()
post("昨日２０メートル観測台行った")
game1038_fullwidth_correction_ack = post("いや、２５メートル観測台行った")
game1038_fullwidth_recall = post("観測台の経験は？")
game1038_fullwidth_state = srv.experience_index.get("観測台") == ["昨日２５メートル観測台に行った"] and len(srv.experience_index.get("__order__", [])) == 1
srv.experience_index.clear()
post("昨日20メートル観測台に行きました")
game1038_cross_correction_ack = post("いや、25メートル観測台行った")
game1038_cross_recall = post("観測台の経験は？")
game1038_cross_state = srv.experience_index.get("観測台") == ["昨日25メートル観測台に行きました"] and len(srv.experience_index.get("__order__", [])) == 1
srv.experience_index.clear()
post("昨日20メートル観測台へ行った")
game1038_he_correction_ack = post("いや、25メートル観測台へ行った")
game1038_he_recall = post("観測台の経験は？")
game1038_he_state = srv.experience_index.get("観測台") == ["昨日25メートル観測台へ行った"] and len(srv.experience_index.get("__order__", [])) == 1
srv.experience_index.clear()
post("昨日母と20メートル観測台行った")
game1038_adjunct_correction_ack = post("いや、25メートル観測台行った")
game1038_adjunct_recall = post("観測台の経験は？")
game1038_adjunct_state = srv.experience_index.get("観測台") == ["昨日母と25メートル観測台に行った"] and len(srv.experience_index.get("__order__", [])) == 1
srv.experience_index.clear()
post("昨日20メートル観測台行った")
game1038_wrongtime_ack = post("いや、今日25メートル観測台行った")
game1038_wrongtime_state = srv.experience_index.get("観測台") == ["昨日20メートル観測台に行った", "今日25メートル観測台に行った"]
srv.experience_index.clear()
post("昨日20メートル観測台行った")
game1038_wrongdest_ack = post("いや、25メートル測地台行った")
game1038_wrongdest_state = srv.experience_index.get("観測台") == ["昨日20メートル観測台に行った"] and srv.experience_index.get("測地台") == ["25メートル測地台に行った"]
srv.experience_index.clear()
post("昨日2回観測台行った")
game1038_count_target_ack = post("いや、25メートル観測台行った")
game1038_count_target_state = srv.experience_index.get("観測台") == ["昨日2回観測台に行った", "25メートル観測台に行った"] and srv.experience_index.get("__counts__", {}).get("昨日2回観測台に行った") == 2
srv.experience_index.clear()
post("昨日20メートル観測台行った")
game1038_malformed_ack = post("いや、十十メートル観測台行った")
game1038_malformed_state = srv.experience_index.get("観測台") == ["昨日20メートル観測台に行った"] and len(srv.experience_index.get("__order__", [])) == 1
srv.experience_index.clear()
srv.experience_index.update(game1038_saved_index)
game1038_ok = (
    game1038_ni_state and game1038_kanji_state and game1038_fullwidth_state and game1038_cross_state and game1038_he_state and game1038_adjunct_state
    and game1038_wrongtime_state and game1038_wrongdest_state and game1038_count_target_state and game1038_malformed_state
    and game1038_ni_correction_ack == "はい。" and game1038_ni_recall == "昨日25メートル観測台に行った。"
    and game1038_kanji_correction_ack == "はい。" and game1038_kanji_recall == "昨日25メートル観測台に行った。"
    and game1038_fullwidth_correction_ack == "はい。" and game1038_fullwidth_recall == "昨日２５メートル観測台に行った。"
    and game1038_cross_correction_ack == "はい。" and game1038_cross_recall == "昨日25メートル観測台に行きました。"
    and game1038_he_correction_ack == "はい。" and game1038_he_recall == "昨日25メートル観測台へ行った。"
    and game1038_adjunct_correction_ack == "はい。" and game1038_adjunct_recall == "昨日母と25メートル観測台に行った。"
    and game1038_wrongtime_ack == "はい。" and game1038_wrongdest_ack == "はい。" and game1038_count_target_ack == "はい。"
    and game1038_malformed_ack.startswith("すみません")
)
print("game1038_movement_length_correction_ok:", game1038_ok)

'''
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
old='''    "game1037_nidrop_length_quantity_ok": game1037_ok,
'''
new='''    "game1038_movement_length_correction_ok": game1038_ok,
    "game1037_nidrop_length_quantity_ok": game1037_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture inserted')
