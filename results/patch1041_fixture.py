from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1040 valid non-length multi-kanji/fullwidth quantity。object counter/duration/volume が
'''
fixture='''#1041 duration movement quantity。`2時間測時台行った` が fused topic ではなく
# bare destination topic+canonical `に` movement になり、bare/full-action correction へ届くことを pin。
# 測時台/観時塔は insertion 前 grep 0。
import copy as _copy1041
game1041_saved_index = _copy1041.deepcopy(dict(srv.experience_index))
game1041_saved_knowledge = _copy1041.deepcopy(dict(srv.knowledge_index))

def game1041_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

game1041_reset()
game1041_write = post("昨日2時間測時台行った")
game1041_exact_drop = post("昨日2時間測時台行った？")
game1041_exact_explicit = post("昨日2時間測時台に行った？")
game1041_bare_query = post("昨日測時台行った？")
game1041_recall = post("測時台の経験は？")
game1041_state = srv.experience_index.get("測時台") == ["昨日2時間測時台に行った"] and "2時間測時台" not in srv.experience_index and not srv.knowledge_index
game1041_reset()
post("昨日二時間測時台行った")
game1041_kanji_ascii_exact = post("昨日2時間測時台行った？")
game1041_kanji_fullwidth_exact = post("昨日２時間測時台行った？")
game1041_kanji_state = srv.experience_index.get("測時台") == ["昨日二時間測時台に行った"] and "二時間測時台" not in srv.experience_index
game1041_reset()
post("昨日２時間測時台行った")
game1041_fullwidth_ascii_exact = post("昨日2時間測時台行った？")
game1041_fullwidth_kanji_exact = post("昨日二時間測時台行った？")
game1041_fullwidth_state = srv.experience_index.get("測時台") == ["昨日２時間測時台に行った"] and "２時間測時台" not in srv.experience_index
game1041_reset()
game1041_future_write = post("明日2時間測時台行く")
game1041_future_bare = post("明日測時台行く？")
game1041_future_exact = post("明日2時間測時台行く？")
game1041_future_recall = post("測時台の経験は？")
game1041_future_state = srv.experience_index.get("測時台") == ["明日2時間測時台に行く予定"] and "2時間測時台" not in srv.experience_index
game1041_reset()
game1041_negative_ack = post("昨日2時間測時台行かなかった")
game1041_negative_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []
game1041_reset()
post("昨日2時間測時台行った")
game1041_ni_correction_ack = post("いや、3時間測時台行った")
game1041_ni_correction_state = srv.experience_index.get("測時台") == ["昨日3時間測時台に行った"] and len(srv.experience_index.get("__order__", [])) == 1
game1041_reset()
post("昨日2時間測時台に行った")
game1041_explicit_correction_ack = post("いや、3時間測時台に行った")
game1041_explicit_correction_state = srv.experience_index.get("測時台") == ["昨日3時間測時台に行った"] and len(srv.experience_index.get("__order__", [])) == 1
game1041_reset()
post("昨日２時間測時台行った")
game1041_fullwidth_bare_correction_ack = post("いや、３時間だけ")
game1041_fullwidth_bare_correction_state = srv.experience_index.get("測時台") == ["昨日３時間測時台に行った"] and len(srv.experience_index.get("__order__", [])) == 1
game1041_reset()
post("昨日母と2時間測時台行った")
game1041_adjunct_correction_ack = post("いや、3時間だけ")
game1041_adjunct_correction_state = srv.experience_index.get("測時台") == ["昨日母と3時間測時台に行った"] and len(srv.experience_index.get("__order__", [])) == 1
game1041_reset()
post("昨日2時間観時塔へ行った")
game1041_he_correction_ack = post("いや、3時間観時塔へ行った")
game1041_he_correction_state = srv.experience_index.get("観時塔") == ["昨日3時間観時塔へ行った"] and len(srv.experience_index.get("__order__", [])) == 1
game1041_reset()
post("昨日2回測時台行った")
game1041_count_target_ack = post("いや、3時間測時台行った")
game1041_count_target_state = srv.experience_index.get("測時台", [])[0] == "昨日2回測時台に行った" and srv.experience_index.get("__counts__", {}).get("昨日2回測時台に行った") == 2
game1041_reset()
post("昨日2時間測時台行った")
game1041_malformed_correction_ack = post("いや、十十時間測時台行った")
game1041_malformed_correction_state = srv.experience_index.get("測時台") == ["昨日2時間測時台に行った"] and len(srv.experience_index.get("__order__", [])) == 1 and not srv.knowledge_index
game1041_reset()
game1041_malformed_write_ack = post("昨日十十時間測時台行った")
game1041_malformed_write_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []
game1041_reset()
srv.experience_index.update(game1041_saved_index)
srv.knowledge_index.update(game1041_saved_knowledge)
game1041_ok = (
    game1041_state and game1041_kanji_state and game1041_fullwidth_state and game1041_future_state and game1041_negative_state
    and game1041_ni_correction_state and game1041_explicit_correction_state and game1041_fullwidth_bare_correction_state and game1041_adjunct_correction_state and game1041_he_correction_state
    and game1041_count_target_state and game1041_malformed_correction_state and game1041_malformed_write_state
    and game1041_write == "はい。" and game1041_exact_drop == "昨日2時間測時台に行った。" and game1041_exact_explicit == "昨日2時間測時台に行った。" and game1041_bare_query == "昨日2時間測時台に行った。" and game1041_recall == "昨日2時間測時台に行った。"
    and game1041_kanji_ascii_exact == "昨日二時間測時台に行った。" and game1041_kanji_fullwidth_exact == "昨日二時間測時台に行った。" and game1041_fullwidth_ascii_exact == "昨日２時間測時台に行った。" and game1041_fullwidth_kanji_exact == "昨日２時間測時台に行った。"
    and game1041_future_write == "はい。" and game1041_future_bare == "はい。明日2時間測時台に行く予定。" and game1041_future_exact.startswith("すみません") and game1041_future_recall == "明日2時間測時台に行く予定。"
    and game1041_negative_ack.startswith("すみません") and game1041_malformed_correction_ack.startswith("すみません") and game1041_malformed_write_ack.startswith("すみません")
    and game1041_ni_correction_ack == "はい。" and game1041_explicit_correction_ack == "はい。" and game1041_fullwidth_bare_correction_ack == "はい。" and game1041_adjunct_correction_ack == "はい。" and game1041_he_correction_ack == "はい。" and game1041_count_target_ack == "はい。"
)
print("game1041_duration_movement_quantity_ok:", game1041_ok)

'''
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
old='''    "game1040_nonlength_notation_quantity_ok": game1040_ok,
'''
new='''    "game1041_duration_movement_quantity_ok": game1041_ok,
    "game1040_nonlength_notation_quantity_ok": game1040_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture inserted')
