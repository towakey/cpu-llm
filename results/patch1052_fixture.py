from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='#1051 positive object polarity+quantity simultaneous correction。positive object duration\n'
fixture='''#1052 no-quantity explicit positive inverse。object negative duration targetを
# quantityを落とした positive retractionへ置き換え、independent duplicateを防ぐ。無声映画は insertion 前 grep 0。
import copy as _copy1052
game1052_saved_index = _copy1052.deepcopy(dict(srv.experience_index))
game1052_saved_knowledge = _copy1052.deepcopy(dict(srv.knowledge_index))

def game1052_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

def game1052_correct(base, correction):
    game1052_reset()
    post(base)
    return post(correction)

game1052_base = "昨日2時間無声映画を見なかった"
game1052_reset()
post(game1052_base)
game1052_full_ack = post("いや、無声映画を見た")
game1052_positive_query = post("昨日無声映画を見た？")
game1052_old_negative_query = post("昨日無声映画を2時間見なかった？")
game1052_recall = post("無声映画の経験は？")
game1052_full_state = srv.experience_index.get("無声映画") == ["昨日無声映画を見た"]
game1052_polite_ack = game1052_correct(game1052_base, "いや、無声映画を見ました")
game1052_polite_state = srv.experience_index.get("無声映画") == ["昨日無声映画を見ました"]
game1052_explicit_time_ack = game1052_correct(game1052_base, "いや、昨日無声映画を見た")
game1052_explicit_time_state = srv.experience_index.get("無声映画") == ["昨日無声映画を見た"]
game1052_wrong_time_ack = game1052_correct(game1052_base, "いや、おととい無声映画を見た")
game1052_wrong_time_state = srv.experience_index.get("無声映画") == ["昨日無声映画を2時間見なかった", "2日前無声映画を見た"]
game1052_adjunct_base = "昨日母と2時間無声映画を見なかった"
game1052_adjunct_drop_ack = game1052_correct(game1052_adjunct_base, "いや、無声映画を見た")
game1052_adjunct_drop_state = srv.experience_index.get("無声映画") == ["昨日無声映画を見た"]
game1052_adjunct_same_ack = game1052_correct(game1052_adjunct_base, "いや、母と無声映画を見た")
game1052_adjunct_same_state = srv.experience_index.get("無声映画") == ["昨日無声映画を母と見た"]
game1052_adjunct_canonical_ack = game1052_correct(game1052_adjunct_base, "いや、無声映画を母と見た")
game1052_adjunct_canonical_state = srv.experience_index.get("無声映画") == ["昨日無声映画を母と見た"]
game1052_adjunct_wrong_ack = game1052_correct(game1052_adjunct_base, "いや、父と無声映画を見た")
game1052_adjunct_wrong_state = srv.experience_index.get("無声映画") == ["昨日無声映画を母と2時間見なかった", "無声映画を父と見た"]
game1052_clock_ack = game1052_correct("昨日10時に2時間無声映画を見なかった", "いや、無声映画を見た")
game1052_clock_state = srv.experience_index.get("無声映画") == ["昨日無声映画を見た"]
game1052_wrong_object_ack = game1052_correct(game1052_base, "いや、立体映画を見た")
game1052_wrong_object_state = srv.experience_index.get("無声映画") == ["昨日無声映画を2時間見なかった"] and srv.experience_index.get("立体映画") == ["立体映画を見た"]
game1052_wrong_action_ack = game1052_correct(game1052_base, "いや、無声映画を売った")
game1052_wrong_action_state = srv.experience_index.get("無声映画") == ["昨日無声映画を2時間見なかった", "無声映画を売った"]
game1052_future_ack = game1052_correct("明日2時間無声映画を見る予定", "いや、無声映画を見た")
game1052_future_state = srv.experience_index.get("無声映画") == ["明日無声映画を2時間見る予定", "無声映画を見た"]
game1052_quantity_ack = game1052_correct(game1052_base, "いや、3時間無声映画を見た")
game1052_quantity_state = srv.experience_index.get("無声映画") == ["昨日無声映画を3時間見た"]
game1052_quantity_canonical_ack = game1052_correct(game1052_base, "いや、無声映画を3時間見た")
game1052_quantity_canonical_state = srv.experience_index.get("無声映画") == ["昨日無声映画を3時間見た"]
game1052_objectless_ack = game1052_correct(game1052_base, "いや、見た")
game1052_objectless_state = srv.experience_index.get("無声映画") == ["昨日無声映画を見た"]
game1052_bare_negative_ack = game1052_correct("昨日無声映画を見なかった", "いや、無声映画を見た")
game1052_bare_negative_state = srv.experience_index.get("無声映画") == ["昨日無声映画を見た"]
game1052_reset()
srv.experience_index.update(game1052_saved_index)
srv.knowledge_index.update(game1052_saved_knowledge)
game1052_parse_ok = all((
    srv.negative_positive_correction_match("無声映画", "昨日無声映画を2時間見なかった", "無声映画を見た", inverse_positive=True),
    not srv.negative_positive_correction_match("無声映画", "昨日無声映画を2時間見なかった", "無声映画を見た"),
    not srv.negative_positive_correction_match("無声映画", "昨日無声映画を2時間見なかった", "無声映画を売った", inverse_positive=True),
    not srv.negative_positive_correction_match("無声映画", "昨日無声映画を2時間見なかった", "無声映画を3時間見た", inverse_positive=True),
))
game1052_ok = (
    game1052_full_state and game1052_polite_state and game1052_explicit_time_state and game1052_wrong_time_state and game1052_adjunct_drop_state and game1052_adjunct_same_state and game1052_adjunct_canonical_state and game1052_adjunct_wrong_state and game1052_clock_state and game1052_wrong_object_state and game1052_wrong_action_state and game1052_future_state
    and game1052_quantity_state and game1052_quantity_canonical_state and game1052_objectless_state and game1052_bare_negative_state and game1052_parse_ok
    and game1052_full_ack == "はい。" and game1052_positive_query == "昨日無声映画を見た。" and game1052_old_negative_query.startswith("すみません") and game1052_recall == "昨日無声映画を見た。"
    and game1052_polite_ack == "はい。" and game1052_explicit_time_ack == "はい。" and game1052_wrong_time_ack == "はい。" and game1052_adjunct_drop_ack == "はい。" and game1052_adjunct_same_ack == "はい。" and game1052_adjunct_canonical_ack == "はい。" and game1052_adjunct_wrong_ack == "はい。" and game1052_clock_ack == "はい。" and game1052_wrong_object_ack == "はい。" and game1052_wrong_action_ack == "はい。" and game1052_future_ack == "はい。" and game1052_quantity_ack == "はい。" and game1052_quantity_canonical_ack == "はい。" and game1052_objectless_ack == "はい。" and game1052_bare_negative_ack == "はい。"
)
print("game1052_noquantity_explicit_positive_inverse_ok:", game1052_ok)

'''
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
old='''    "game1051_positive_object_polarity_quantity_correction_ok": game1051_ok,
'''
new='''    "game1052_noquantity_explicit_positive_inverse_ok": game1052_ok,
    "game1051_positive_object_polarity_quantity_correction_ok": game1051_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture1052 inserted')
