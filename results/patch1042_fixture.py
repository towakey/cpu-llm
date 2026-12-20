from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1041 duration movement quantity。`2時間測時台行った` が fused topic ではなく
'''
fixture='''#1042 future ni-drop exact quantity query。`明日2時間予測台行く？` が
# quantity movement plan へ届き、数値表記差だけで denial しないことを pin。
# 予測台は insertion 前 grep 0。
import copy as _copy1042
game1042_saved_index = _copy1042.deepcopy(dict(srv.experience_index))
game1042_saved_knowledge = _copy1042.deepcopy(dict(srv.knowledge_index))

def game1042_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

game1042_reset()
game1042_write = post("明日2時間予測台行く")
game1042_exact_ascii = post("明日2時間予測台行く？")
game1042_exact_fullwidth = post("明日２時間予測台行く？")
game1042_exact_kanji = post("明日二時間予測台行く？")
game1042_exact_twenty = post("明日二十時間予測台行く？")
game1042_different_quantity = post("明日3時間予測台行く？")
game1042_bare_query = post("明日予測台行く？")
game1042_explicit_ascii = post("明日2時間予測台に行く？")
game1042_explicit_fullwidth = post("明日２時間予測台に行く？")
game1042_explicit_kanji = post("明日二時間予測台に行く？")
game1042_polite_exact = post("明日2時間予測台行きますか？")
game1042_state = srv.experience_index.get("予測台") == ["明日2時間予測台に行く予定"] and not srv.knowledge_index
game1042_reset()
post("明日二時間予測台行く")
game1042_stored_kanji_ascii = post("明日2時間予測台行く？")
game1042_stored_kanji_fullwidth = post("明日２時間予測台行く？")
game1042_reset()
post("明日２時間予測台行く")
game1042_stored_fullwidth_ascii = post("明日2時間予測台行く？")
game1042_stored_fullwidth_kanji = post("明日二時間予測台行く？")
game1042_reset()
post("明日母と2時間予測台行く")
game1042_adjunct_exact = post("明日2時間予測台行く？")
game1042_adjunct_bare = post("明日予測台行く？")
game1042_reset()
post("明日20メートル予測台行く")
game1042_length_exact = post("明日20メートル予測台行く？")
game1042_length_fullwidth = post("明日２０メートル予測台行く？")
game1042_length_different = post("明日30メートル予測台行く？")
game1042_reset()
post("明日2回予測台行く")
game1042_count_exact = post("明日2回予測台行く？")
game1042_count_fullwidth = post("明日２回予測台行く？")
game1042_count_different = post("明日3回予測台行く？")
game1042_interrogative_guard = srv.parse_future_yesno_plan_query("24日何する？") is None and srv.parse_future_yesno_plan_query("明日2時間何する？") is None and srv.parse_future_yesno_plan_query("明日どこ行く？") is None
game1042_reset()
srv.experience_index.update(game1042_saved_index)
srv.knowledge_index.update(game1042_saved_knowledge)
game1042_ok = (
    game1042_state and game1042_interrogative_guard
    and game1042_write == "はい。"
    and game1042_exact_ascii == "はい。明日2時間予測台に行く予定。" and game1042_exact_fullwidth == "はい。明日2時間予測台に行く予定。" and game1042_exact_kanji == "はい。明日2時間予測台に行く予定。"
    and game1042_exact_twenty == "その予定は覚えていません。" and game1042_different_quantity == "その予定は覚えていません。"
    and game1042_bare_query == "はい。明日2時間予測台に行く予定。"
    and game1042_explicit_ascii == "はい。明日2時間予測台に行く予定。" and game1042_explicit_fullwidth == "はい。明日2時間予測台に行く予定。" and game1042_explicit_kanji == "はい。明日2時間予測台に行く予定。"
    and game1042_polite_exact == "はい。明日2時間予測台に行く予定。"
    and game1042_stored_kanji_ascii == "はい。明日二時間予測台に行く予定。" and game1042_stored_kanji_fullwidth == "はい。明日二時間予測台に行く予定。"
    and game1042_stored_fullwidth_ascii == "はい。明日２時間予測台に行く予定。" and game1042_stored_fullwidth_kanji == "はい。明日２時間予測台に行く予定。"
    and game1042_adjunct_exact == "はい。明日母と2時間予測台に行く予定。" and game1042_adjunct_bare == "はい。明日母と2時間予測台に行く予定。"
    and game1042_length_exact == "はい。明日20メートル予測台に行く予定。" and game1042_length_fullwidth == "はい。明日20メートル予測台に行く予定。" and game1042_length_different == "その予定は覚えていません。"
    and game1042_count_exact == "はい。明日2回予測台に行く予定。" and game1042_count_fullwidth == "はい。明日2回予測台に行く予定。" and game1042_count_different == "その予定は覚えていません。"
)
print("game1042_future_quantity_ni_query_ok:", game1042_ok)

'''
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
old='''    "game1041_duration_movement_quantity_ok": game1041_ok,
'''
new='''    "game1042_future_quantity_ni_query_ok": game1042_ok,
    "game1041_duration_movement_quantity_ok": game1041_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture inserted')
