from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1063 negative drop-wo companion steal修正。`昨日母と確認しなかった` が object `母と` に'''
assert s.count(marker)==1
fixture='''#1064 positive-target polarity+quantity addition。bare positive targetへの quantity付き
# negative correctionを rewriteへ。確認/練習は fixed stem lexicon noun例外、困り/泳ぎ/映画/測時台は確立済み fixture noun。
import copy as _copy1064
game1064_saved_index = _copy1064.deepcopy(dict(srv.experience_index))
game1064_saved_knowledge = _copy1064.deepcopy(dict(srv.knowledge_index))

def game1064_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

def game1064_correct(base, correction):
    game1064_reset()
    post(base)
    return post(correction)

game1064_reset()
post("昨日確認した")
game1064_full_ack = post("いや、3時間確認しなかった")
game1064_new_query = post("昨日3時間確認しなかった？")
game1064_bare_query = post("昨日確認した？")
game1064_positive_query = post("昨日3時間確認した？")
game1064_recall = post("確認の経験は？")
game1064_full_state = srv.experience_index.get("確認") == ["昨日3時間確認しなかった"]
game1064_polite_target_ack = game1064_correct("昨日確認しました", "いや、3時間確認しなかった")
game1064_polite_target_state = srv.experience_index.get("確認") == ["昨日3時間確認しなかった"]
game1064_polite_in_ack = game1064_correct("昨日確認した", "いや、3時間確認しませんでした")
game1064_polite_in_state = srv.experience_index.get("確認") == ["昨日3時間確認しませんでした"]
game1064_intransitive_ack = game1064_correct("昨日困った", "いや、3時間困らなかった")
game1064_intransitive_state = srv.experience_index.get("困り") == ["昨日3時間困らなかった"]
game1064_length_ack = game1064_correct("昨日泳いだ", "いや、25メートル泳がなかった")
game1064_length_state = srv.experience_index.get("泳ぎ") == ["昨日25メートル泳がなかった"]
game1064_object_ack = game1064_correct("昨日映画を見た", "いや、3時間映画を見なかった")
game1064_object_state = srv.experience_index.get("映画") == ["昨日映画を3時間見なかった"]
game1064_movement_ack = game1064_correct("昨日測時台行った", "いや、3時間測時台行かなかった")
game1064_movement_state = srv.experience_index.get("測時台") == ["昨日3時間測時台に行かなかった"]
game1064_movement_length_ack = game1064_correct("昨日測時台行った", "いや、25メートル測時台行かなかった")
game1064_movement_length_state = srv.experience_index.get("測時台") == ["昨日25メートル測時台に行かなかった"]
game1064_time_ack = game1064_correct("昨日確認した", "いや、昨日3時間確認しなかった")
game1064_time_state = srv.experience_index.get("確認") == ["昨日3時間確認しなかった"]
game1064_minutes_ack = game1064_correct("昨日確認した", "いや、30分確認しなかった")
game1064_minutes_state = srv.experience_index.get("確認") == ["昨日30分確認しなかった"]
game1064_clock_ack = game1064_correct("昨日10時に確認した", "いや、3時間確認しなかった")
game1064_clock_state = srv.experience_index.get("確認") == ["昨日10時に3時間確認しなかった"]
game1064_adjunct_drop_ack = game1064_correct("昨日母と泳いだ", "いや、3時間泳がなかった")
game1064_adjunct_drop_state = srv.experience_index.get("泳ぎ") == ["昨日母と3時間泳がなかった"]
game1064_adjunct_same_ack = game1064_correct("昨日母と泳いだ", "いや、母と3時間泳がなかった")
game1064_adjunct_same_state = srv.experience_index.get("泳ぎ") == ["昨日母と3時間泳がなかった"]
game1064_adjunct_wrong_ack = game1064_correct("昨日母と泳いだ", "いや、父と3時間泳がなかった")
game1064_adjunct_wrong_state = srv.experience_index.get("泳ぎ") == ["昨日母と泳いだ"]
game1064_wrong_time_ack = game1064_correct("昨日確認した", "いや、おととい3時間確認しなかった")
game1064_wrong_time_state = srv.experience_index.get("確認") == ["昨日確認した"]
game1064_wrong_action_ack = game1064_correct("昨日確認した", "いや、3時間練習しなかった")
game1064_wrong_action_state = srv.experience_index.get("確認") == ["昨日確認した"]
game1064_count_ack = game1064_correct("昨日確認した", "いや、3回確認しなかった")
game1064_count_state = srv.experience_index.get("確認") == ["昨日確認した"]
game1064_length_suru_ack = game1064_correct("昨日確認した", "いや、20メートル確認しなかった")
game1064_length_suru_state = srv.experience_index.get("確認") == ["昨日確認した"]
game1064_malformed_ack = game1064_correct("昨日確認した", "いや、十十時間確認しなかった")
game1064_malformed_state = srv.experience_index.get("確認") == ["昨日確認した"]
game1064_reset()
srv.experience_index.update(game1064_saved_index)
srv.knowledge_index.update(game1064_saved_knowledge)
game1064_ok = (
    game1064_full_state and game1064_polite_target_state and game1064_polite_in_state and game1064_intransitive_state and game1064_length_state and game1064_object_state and game1064_movement_state and game1064_movement_length_state and game1064_time_state and game1064_minutes_state and game1064_clock_state and game1064_adjunct_drop_state and game1064_adjunct_same_state and game1064_adjunct_wrong_state and game1064_wrong_time_state and game1064_wrong_action_state and game1064_count_state and game1064_length_suru_state and game1064_malformed_state
    and game1064_new_query == "昨日3時間確認しなかった。" and game1064_positive_query == "昨日3時間確認しなかった。" and game1064_recall == "昨日3時間確認しなかった。"
    and game1064_bare_query.startswith("すみません")
    and game1064_full_ack == "はい。" and game1064_polite_target_ack == "はい。" and game1064_polite_in_ack == "はい。" and game1064_intransitive_ack == "はい。" and game1064_length_ack == "はい。" and game1064_object_ack == "はい。" and game1064_movement_ack == "はい。" and game1064_movement_length_ack == "はい。" and game1064_time_ack == "はい。" and game1064_minutes_ack == "はい。" and game1064_clock_ack == "はい。" and game1064_adjunct_drop_ack == "はい。" and game1064_adjunct_same_ack == "はい。"
    and game1064_adjunct_wrong_ack.startswith("すみません") and game1064_wrong_time_ack.startswith("すみません") and game1064_wrong_action_ack.startswith("すみません") and game1064_count_ack.startswith("すみません") and game1064_length_suru_ack.startswith("すみません") and game1064_malformed_ack.startswith("すみません")
)
print("game1064_positive_polarity_quantity_addition_ok:", game1064_ok)

'''
s=s.replace(marker,fixture+marker,1)
key_marker='''    "game1063_negative_dropwo_companion_ok": game1063_ok,'''
assert s.count(key_marker)==1
s=s.replace(key_marker,'''    "game1064_positive_polarity_quantity_addition_ok": game1064_ok,
'''+key_marker,1)
p.write_text(s)
print('fixture1064 inserted')
