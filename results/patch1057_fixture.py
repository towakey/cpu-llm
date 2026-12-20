from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1056 objectless suru/drop-wo duration write corruption fix。clock steal (`2時`+topic `間`)と'''
assert s.count(marker)==1
fixture='''#1057 suru quantity correction lifecycle。both-quantity duration replacement + addition/removal。
# 確認/練習は fixed stem lexicon nounで static grep 0にできない既存例外(#1036/#1056と同じクラス)。
import copy as _copy1057
game1057_saved_index = _copy1057.deepcopy(dict(srv.experience_index))
game1057_saved_knowledge = _copy1057.deepcopy(dict(srv.knowledge_index))

def game1057_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

def game1057_correct(base, correction):
    game1057_reset()
    post(base)
    return post(correction)

game1057_reset()
post("昨日確認した")
game1057_add_ack = post("いや、2時間確認した")
game1057_add_bare_query = post("昨日確認した？")
game1057_add_exact_query = post("昨日2時間確認した？")
game1057_add_kanji_query = post("昨日二時間確認した？")
game1057_add_recall = post("確認の経験は？")
game1057_add_state = srv.experience_index.get("確認") == ["昨日2時間確認した"]
game1057_reset()
post("昨日2時間確認した")
game1057_remove_ack = post("いや、確認した")
game1057_remove_query = post("昨日確認した？")
game1057_remove_recall = post("確認の経験は？")
game1057_remove_state = srv.experience_index.get("確認") == ["昨日確認した"]
game1057_replace_ack = game1057_correct("昨日2時間確認した", "いや、3時間確認した")
game1057_replace_state = srv.experience_index.get("確認") == ["昨日3時間確認した"]
game1057_add_polite_ack = game1057_correct("昨日確認した", "いや、2時間確認しました")
game1057_add_polite_state = srv.experience_index.get("確認") == ["昨日2時間確認しました"]
game1057_add_time_ack = game1057_correct("昨日確認した", "いや、昨日2時間確認した")
game1057_add_time_state = srv.experience_index.get("確認") == ["昨日2時間確認した"]
game1057_add_fullwidth_ack = game1057_correct("昨日確認した", "いや、２時間確認した")
game1057_add_fullwidth_state = srv.experience_index.get("確認") == ["昨日２時間確認した"]
game1057_add_minutes_ack = game1057_correct("昨日確認した", "いや、30分確認した")
game1057_add_minutes_state = srv.experience_index.get("確認") == ["昨日30分確認した"]
game1057_remove_kanji_ack = game1057_correct("昨日二時間確認した", "いや、確認した")
game1057_remove_kanji_state = srv.experience_index.get("確認") == ["昨日確認した"]
game1057_adjunct_add_drop_ack = game1057_correct("昨日母と確認した", "いや、2時間確認した")
game1057_adjunct_add_drop_state = srv.experience_index.get("確認") == ["昨日母と2時間確認した"]
game1057_adjunct_add_same_ack = game1057_correct("昨日母と確認した", "いや、母と2時間確認した")
game1057_adjunct_add_same_state = srv.experience_index.get("確認") == ["昨日母と2時間確認した"]
game1057_adjunct_remove_drop_ack = game1057_correct("昨日母と2時間確認した", "いや、確認した")
game1057_adjunct_remove_drop_state = srv.experience_index.get("確認") == ["昨日母と確認した"]
game1057_adjunct_wrong_ack = game1057_correct("昨日母と確認した", "いや、父と2時間確認した")
game1057_adjunct_wrong_state = srv.experience_index.get("確認") == ["昨日母と確認した", "父と2時間確認した"]
game1057_clock_add_ack = game1057_correct("昨日10時に確認した", "いや、2時間確認した")
game1057_clock_add_state = srv.experience_index.get("確認") == ["昨日10時に2時間確認した"]
game1057_clock_remove_ack = game1057_correct("昨日10時に2時間確認した", "いや、確認した")
game1057_clock_remove_state = srv.experience_index.get("確認") == ["昨日10時に確認した"]
game1057_wrong_time_ack = game1057_correct("昨日確認した", "いや、おととい2時間確認した")
game1057_wrong_time_state = srv.experience_index.get("確認") == ["昨日確認した", "2日前2時間確認した"]
game1057_wrong_action_ack = game1057_correct("昨日確認した", "いや、2時間予約した")
game1057_wrong_action_state = srv.experience_index.get("確認") == ["昨日確認した"] and srv.experience_index.get("予約") == ["2時間予約した"]
game1057_future_ack = game1057_correct("明日確認する予定", "いや、2時間確認した")
game1057_future_state = srv.experience_index.get("確認") == ["明日確認する予定", "2時間確認した"]
game1057_count_ack = game1057_correct("昨日確認した", "いや、3回確認した")
game1057_count_state = srv.experience_index.get("確認") == ["昨日確認した"]
game1057_count_remove_ack = game1057_correct("昨日3回確認した", "いや、確認した")
game1057_count_remove_state = srv.experience_index.get("確認") == ["昨日3回確認した", "確認した"]
game1057_malformed_ack = game1057_correct("昨日確認した", "いや、十十時間確認した")
game1057_malformed_state = srv.experience_index.get("確認") == ["昨日確認した"]
game1057_length_add_ack = game1057_correct("昨日練習した", "いや、20メートル練習した")
game1057_length_add_state = srv.experience_index.get("練習") == ["昨日20メートル練習した"]
game1057_length_remove_ack = game1057_correct("昨日20メートル練習した", "いや、練習した")
game1057_length_remove_state = srv.experience_index.get("練習") == ["昨日練習した"]
game1057_length_replace_ack = game1057_correct("昨日20メートル練習した", "いや、25メートル練習した")
game1057_length_replace_state = srv.experience_index.get("練習") == ["昨日25メートル練習した"]
game1057_reset()
srv.experience_index.update(game1057_saved_index)
srv.knowledge_index.update(game1057_saved_knowledge)
game1057_ok = (
    game1057_add_state and game1057_remove_state and game1057_replace_state and game1057_add_polite_state and game1057_add_time_state and game1057_add_fullwidth_state and game1057_add_minutes_state and game1057_remove_kanji_state and game1057_adjunct_add_drop_state and game1057_adjunct_add_same_state and game1057_adjunct_remove_drop_state and game1057_adjunct_wrong_state and game1057_clock_add_state and game1057_clock_remove_state and game1057_wrong_time_state and game1057_wrong_action_state and game1057_future_state and game1057_count_state and game1057_count_remove_state and game1057_malformed_state and game1057_length_add_state and game1057_length_remove_state and game1057_length_replace_state
    and game1057_add_bare_query == "昨日2時間確認した。" and game1057_add_exact_query == "昨日2時間確認した。" and game1057_add_kanji_query == "昨日2時間確認した。" and game1057_add_recall == "昨日2時間確認した。" and game1057_remove_query == "昨日確認した。" and game1057_remove_recall == "昨日確認した。"
    and game1057_add_ack == "はい。" and game1057_remove_ack == "はい。" and game1057_replace_ack == "はい。" and game1057_add_polite_ack == "はい。" and game1057_add_time_ack == "はい。" and game1057_add_fullwidth_ack == "はい。" and game1057_add_minutes_ack == "はい。" and game1057_remove_kanji_ack == "はい。" and game1057_adjunct_add_drop_ack == "はい。" and game1057_adjunct_add_same_ack == "はい。" and game1057_adjunct_remove_drop_ack == "はい。" and game1057_adjunct_wrong_ack == "はい。" and game1057_clock_add_ack == "はい。" and game1057_clock_remove_ack == "はい。" and game1057_wrong_time_ack == "はい。" and game1057_wrong_action_ack == "はい。" and game1057_future_ack == "はい。" and game1057_length_add_ack == "はい。" and game1057_length_remove_ack == "はい。" and game1057_length_replace_ack == "はい。"
    and game1057_malformed_ack.startswith("すみません")
)
print("game1057_suru_quantity_correction_ok:", game1057_ok)

'''
s=s.replace(marker,fixture+marker,1)
key_marker='''    "game1056_suru_duration_write_ok": game1056_ok,'''
assert s.count(key_marker)==1
s=s.replace(key_marker,'''    "game1057_suru_quantity_correction_ok": game1057_ok,
'''+key_marker,1)
p.write_text(s)
print('fixture1057 inserted')
