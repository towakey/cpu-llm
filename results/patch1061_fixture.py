from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1060 negative suru positive inverse。quantity付き negative suru targetへの positive correctionを'''
assert s.count(marker)==1
fixture='''#1061 positive suru target polarity+quantity simultaneous correction。quantity付き positive suru targetへの
# negative correctionを rewriteへ。確認/練習は fixed stem lexicon nounで static grep 0にできない既存例外。
import copy as _copy1061
game1061_saved_index = _copy1061.deepcopy(dict(srv.experience_index))
game1061_saved_knowledge = _copy1061.deepcopy(dict(srv.knowledge_index))

def game1061_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

def game1061_correct(base, correction):
    game1061_reset()
    post(base)
    return post(correction)

game1061_reset()
post("昨日2時間確認した")
game1061_full_ack = post("いや、3時間確認しなかった")
game1061_new_query = post("昨日3時間確認しなかった？")
game1061_old_query = post("昨日2時間確認した？")
game1061_positive_query = post("昨日3時間確認した？")
game1061_recall = post("確認の経験は？")
game1061_full_state = srv.experience_index.get("確認") == ["昨日3時間確認しなかった"]
game1061_polite_in_ack = game1061_correct("昨日2時間確認した", "いや、3時間確認しませんでした")
game1061_polite_in_state = srv.experience_index.get("確認") == ["昨日3時間確認しませんでした"]
game1061_polite_target_ack = game1061_correct("昨日2時間確認しました", "いや、3時間確認しなかった")
game1061_polite_target_state = srv.experience_index.get("確認") == ["昨日3時間確認しなかった"]
game1061_time_ack = game1061_correct("昨日2時間確認した", "いや、昨日3時間確認しなかった")
game1061_time_state = srv.experience_index.get("確認") == ["昨日3時間確認しなかった"]
game1061_minutes_ack = game1061_correct("昨日2時間確認した", "いや、30分確認しなかった")
game1061_minutes_state = srv.experience_index.get("確認") == ["昨日30分確認しなかった"]
game1061_fullwidth_ack = game1061_correct("昨日2時間確認した", "いや、３時間確認しなかった")
game1061_fullwidth_state = srv.experience_index.get("確認") == ["昨日３時間確認しなかった"]
game1061_adjunct_drop_ack = game1061_correct("昨日母と2時間確認した", "いや、3時間確認しなかった")
game1061_adjunct_drop_state = srv.experience_index.get("確認") == ["昨日母と3時間確認しなかった"]
game1061_adjunct_same_ack = game1061_correct("昨日母と2時間確認した", "いや、母と3時間確認しなかった")
game1061_adjunct_same_state = srv.experience_index.get("確認") == ["昨日母と3時間確認しなかった"]
game1061_adjunct_wrong_ack = game1061_correct("昨日母と2時間確認した", "いや、父と3時間確認しなかった")
game1061_adjunct_wrong_state = srv.experience_index.get("確認") == ["昨日母と2時間確認した"]
game1061_clock_ack = game1061_correct("昨日10時に2時間確認した", "いや、3時間確認しなかった")
game1061_clock_state = srv.experience_index.get("確認") == ["昨日10時に3時間確認しなかった"]
game1061_wrong_time_ack = game1061_correct("昨日2時間確認した", "いや、おととい3時間確認しなかった")
game1061_wrong_time_state = srv.experience_index.get("確認") == ["昨日2時間確認した"]
game1061_wrong_action_ack = game1061_correct("昨日2時間確認した", "いや、3時間練習しなかった")
game1061_wrong_action_state = srv.experience_index.get("確認") == ["昨日2時間確認した"]
game1061_count_ack = game1061_correct("昨日2時間確認した", "いや、3回確認しなかった")
game1061_count_state = srv.experience_index.get("確認") == ["昨日2時間確認した"]
game1061_length_ack = game1061_correct("昨日2時間確認した", "いや、20メートル確認しなかった")
game1061_length_state = srv.experience_index.get("確認") == ["昨日2時間確認した"]
game1061_malformed_ack = game1061_correct("昨日2時間確認した", "いや、十十時間確認しなかった")
game1061_malformed_state = srv.experience_index.get("確認") == ["昨日2時間確認した"]
game1061_renshu_ack = game1061_correct("昨日2時間練習した", "いや、3時間練習しなかった")
game1061_renshu_state = srv.experience_index.get("練習") == ["昨日3時間練習しなかった"]
game1061_bare_target_ack = game1061_correct("昨日確認した", "いや、3時間確認しなかった")
game1061_bare_target_state = srv.experience_index.get("確認") == ["昨日確認した"]
game1061_reset()
srv.experience_index.update(game1061_saved_index)
srv.knowledge_index.update(game1061_saved_knowledge)
game1061_parse_ok = all((
    srv.positive_duration_quantity_suru_event_parts("確認", "昨日2時間確認した") is not None,
    srv.positive_duration_quantity_suru_event_parts("確認", "昨日確認した") is None,
    srv.positive_duration_quantity_suru_event_parts("確認", "昨日2時間確認しなかった") is None,
))
game1061_ok = (
    game1061_full_state and game1061_polite_in_state and game1061_polite_target_state and game1061_time_state and game1061_minutes_state and game1061_fullwidth_state and game1061_adjunct_drop_state and game1061_adjunct_same_state and game1061_adjunct_wrong_state and game1061_clock_state and game1061_wrong_time_state and game1061_wrong_action_state and game1061_count_state and game1061_length_state and game1061_malformed_state and game1061_renshu_state and game1061_bare_target_state and game1061_parse_ok
    and game1061_new_query == "昨日3時間確認しなかった。" and game1061_positive_query == "昨日3時間確認しなかった。" and game1061_recall == "昨日3時間確認しなかった。"
    and game1061_old_query.startswith("すみません")
    and game1061_full_ack == "はい。" and game1061_polite_in_ack == "はい。" and game1061_polite_target_ack == "はい。" and game1061_time_ack == "はい。" and game1061_minutes_ack == "はい。" and game1061_fullwidth_ack == "はい。" and game1061_adjunct_drop_ack == "はい。" and game1061_adjunct_same_ack == "はい。" and game1061_clock_ack == "はい。" and game1061_renshu_ack == "はい。"
    and game1061_adjunct_wrong_ack.startswith("すみません") and game1061_wrong_time_ack.startswith("すみません") and game1061_wrong_action_ack.startswith("すみません") and game1061_count_ack.startswith("すみません") and game1061_length_ack.startswith("すみません") and game1061_malformed_ack.startswith("すみません") and game1061_bare_target_ack.startswith("すみません")
)
print("game1061_positive_suru_polarity_correction_ok:", game1061_ok)

'''
s=s.replace(marker,fixture+marker,1)
key_marker='''    "game1060_negative_suru_inverse_ok": game1060_ok,'''
assert s.count(key_marker)==1
s=s.replace(key_marker,'''    "game1061_positive_suru_polarity_correction_ok": game1061_ok,
'''+key_marker,1)
p.write_text(s)
print('fixture1061 inserted')
