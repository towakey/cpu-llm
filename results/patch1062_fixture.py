from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1061 positive suru target polarity+quantity simultaneous correction。quantity付き positive suru targetへの'''
assert s.count(marker)==1
fixture='''#1062 negative quantity addition。bare negative targetへの quantity付き negative correctionを
# rewriteへ。確認/練習は fixed stem lexicon nounで static grep 0にできない既存例外。
# 困り/泳ぎ/映画/測時台は game1046-1055で確立済みの fixture noun。
import copy as _copy1062
game1062_saved_index = _copy1062.deepcopy(dict(srv.experience_index))
game1062_saved_knowledge = _copy1062.deepcopy(dict(srv.knowledge_index))

def game1062_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

def game1062_correct(base, correction):
    game1062_reset()
    post(base)
    return post(correction)

game1062_reset()
post("昨日確認しなかった")
game1062_full_ack = post("いや、3時間確認しなかった")
game1062_new_query = post("昨日3時間確認しなかった？")
game1062_bare_query = post("昨日確認しなかった？")
game1062_positive_query = post("昨日3時間確認した？")
game1062_recall = post("確認の経験は？")
game1062_full_state = srv.experience_index.get("確認") == ["昨日3時間確認しなかった"]
game1062_polite_target_ack = game1062_correct("昨日確認しませんでした", "いや、3時間確認しなかった")
game1062_polite_target_state = srv.experience_index.get("確認") == ["昨日3時間確認しなかった"]
game1062_polite_in_ack = game1062_correct("昨日確認しなかった", "いや、3時間確認しませんでした")
game1062_polite_in_state = srv.experience_index.get("確認") == ["昨日3時間確認しませんでした"]
game1062_intransitive_ack = game1062_correct("昨日困らなかった", "いや、3時間困らなかった")
game1062_intransitive_state = srv.experience_index.get("困り") == ["昨日3時間困らなかった"]
game1062_length_ack = game1062_correct("昨日泳がなかった", "いや、25メートル泳がなかった")
game1062_length_state = srv.experience_index.get("泳ぎ") == ["昨日25メートル泳がなかった"]
game1062_object_ack = game1062_correct("昨日映画を見なかった", "いや、3時間映画を見なかった")
game1062_object_state = srv.experience_index.get("映画") == ["昨日映画を3時間見なかった"]
game1062_movement_ack = game1062_correct("昨日測時台行かなかった", "いや、3時間測時台行かなかった")
game1062_movement_state = srv.experience_index.get("測時台") == ["昨日3時間測時台に行かなかった"]
game1062_movement_length_ack = game1062_correct("昨日測時台行かなかった", "いや、25メートル測時台行かなかった")
game1062_movement_length_state = srv.experience_index.get("測時台") == ["昨日25メートル測時台に行かなかった"]
game1062_time_ack = game1062_correct("昨日確認しなかった", "いや、昨日3時間確認しなかった")
game1062_time_state = srv.experience_index.get("確認") == ["昨日3時間確認しなかった"]
game1062_minutes_ack = game1062_correct("昨日確認しなかった", "いや、30分確認しなかった")
game1062_minutes_state = srv.experience_index.get("確認") == ["昨日30分確認しなかった"]
game1062_clock_ack = game1062_correct("昨日10時に確認しなかった", "いや、3時間確認しなかった")
game1062_clock_state = srv.experience_index.get("確認") == ["昨日10時に3時間確認しなかった"]
game1062_adjunct_drop_ack = game1062_correct("昨日母と泳がなかった", "いや、3時間泳がなかった")
game1062_adjunct_drop_state = srv.experience_index.get("泳ぎ") == ["昨日母と3時間泳がなかった"]
game1062_adjunct_same_ack = game1062_correct("昨日母と泳がなかった", "いや、母と3時間泳がなかった")
game1062_adjunct_same_state = srv.experience_index.get("泳ぎ") == ["昨日母と3時間泳がなかった"]
game1062_adjunct_wrong_ack = game1062_correct("昨日母と泳がなかった", "いや、父と3時間泳がなかった")
game1062_adjunct_wrong_state = srv.experience_index.get("泳ぎ") == ["昨日母と泳がなかった"]
game1062_wrong_time_ack = game1062_correct("昨日確認しなかった", "いや、おととい3時間確認しなかった")
game1062_wrong_time_state = srv.experience_index.get("確認") == ["昨日確認しなかった"]
game1062_wrong_action_ack = game1062_correct("昨日確認しなかった", "いや、3時間練習しなかった")
game1062_wrong_action_state = srv.experience_index.get("確認") == ["昨日確認しなかった"]
game1062_count_ack = game1062_correct("昨日確認しなかった", "いや、3回確認しなかった")
game1062_count_state = srv.experience_index.get("確認") == ["昨日確認しなかった"]
game1062_length_suru_ack = game1062_correct("昨日確認しなかった", "いや、20メートル確認しなかった")
game1062_length_suru_state = srv.experience_index.get("確認") == ["昨日確認しなかった"]
game1062_malformed_ack = game1062_correct("昨日確認しなかった", "いや、十十時間確認しなかった")
game1062_malformed_state = srv.experience_index.get("確認") == ["昨日確認しなかった"]
game1062_reset()
srv.experience_index.update(game1062_saved_index)
srv.knowledge_index.update(game1062_saved_knowledge)
game1062_ok = (
    game1062_full_state and game1062_polite_target_state and game1062_polite_in_state and game1062_intransitive_state and game1062_length_state and game1062_object_state and game1062_movement_state and game1062_movement_length_state and game1062_time_state and game1062_minutes_state and game1062_clock_state and game1062_adjunct_drop_state and game1062_adjunct_same_state and game1062_adjunct_wrong_state and game1062_wrong_time_state and game1062_wrong_action_state and game1062_count_state and game1062_length_suru_state and game1062_malformed_state
    and game1062_new_query == "昨日3時間確認しなかった。" and game1062_positive_query == "昨日3時間確認しなかった。" and game1062_recall == "昨日3時間確認しなかった。"
    and game1062_bare_query.startswith("すみません")
    and game1062_full_ack == "はい。" and game1062_polite_target_ack == "はい。" and game1062_polite_in_ack == "はい。" and game1062_intransitive_ack == "はい。" and game1062_length_ack == "はい。" and game1062_object_ack == "はい。" and game1062_movement_ack == "はい。" and game1062_movement_length_ack == "はい。" and game1062_time_ack == "はい。" and game1062_minutes_ack == "はい。" and game1062_clock_ack == "はい。" and game1062_adjunct_drop_ack == "はい。" and game1062_adjunct_same_ack == "はい。"
    and game1062_adjunct_wrong_ack.startswith("すみません") and game1062_wrong_time_ack.startswith("すみません") and game1062_wrong_action_ack.startswith("すみません") and game1062_count_ack.startswith("すみません") and game1062_length_suru_ack.startswith("すみません") and game1062_malformed_ack.startswith("すみません")
)
print("game1062_negative_quantity_addition_ok:", game1062_ok)

'''
s=s.replace(marker,fixture+marker,1)
key_marker='''    "game1061_positive_suru_polarity_correction_ok": game1061_ok,'''
assert s.count(key_marker)==1
s=s.replace(key_marker,'''    "game1062_negative_quantity_addition_ok": game1062_ok,
'''+key_marker,1)
p.write_text(s)
print('fixture1062 inserted')
