from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1058 negative duration suru write/exact scope。#1049 object/#1046 intransitiveと同じ'''
assert s.count(marker)==1
fixture='''#1059 negative suru quantity correction。negative targetへの full-action/bare correctionを
# target replacementへ。確認/練習は fixed stem lexicon nounで static grep 0にできない既存例外。
import copy as _copy1059
game1059_saved_index = _copy1059.deepcopy(dict(srv.experience_index))
game1059_saved_knowledge = _copy1059.deepcopy(dict(srv.knowledge_index))

def game1059_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

def game1059_correct(base, correction):
    game1059_reset()
    post(base)
    return post(correction)

game1059_reset()
post("昨日2時間確認しなかった")
game1059_full_ack = post("いや、3時間確認しなかった")
game1059_new_query = post("昨日3時間確認しなかった？")
game1059_old_query = post("昨日2時間確認しなかった？")
game1059_positive_query = post("昨日3時間確認した？")
game1059_recall = post("確認の経験は？")
game1059_full_state = srv.experience_index.get("確認") == ["昨日3時間確認しなかった"]
game1059_bare_ack = game1059_correct("昨日2時間確認しなかった", "いや、3時間だけ")
game1059_bare_state = srv.experience_index.get("確認") == ["昨日3時間確認しなかった"]
game1059_polite_ack = game1059_correct("昨日2時間確認しなかった", "いや、3時間確認しませんでした")
game1059_polite_state = srv.experience_index.get("確認") == ["昨日3時間確認しなかった"]
game1059_polite_old_ack = game1059_correct("昨日2時間確認しませんでした", "いや、3時間確認しなかった")
game1059_polite_old_state = srv.experience_index.get("確認") == ["昨日3時間確認しませんでした"]
game1059_time_ack = game1059_correct("昨日2時間確認しなかった", "いや、昨日3時間確認しなかった")
game1059_time_state = srv.experience_index.get("確認") == ["昨日3時間確認しなかった"]
game1059_minutes_ack = game1059_correct("昨日2時間確認しなかった", "いや、30分確認しなかった")
game1059_minutes_state = srv.experience_index.get("確認") == ["昨日30分確認しなかった"]
game1059_fullwidth_ack = game1059_correct("昨日2時間確認しなかった", "いや、３時間確認しなかった")
game1059_fullwidth_state = srv.experience_index.get("確認") == ["昨日３時間確認しなかった"]
game1059_kanji_ack = game1059_correct("昨日二時間確認しなかった", "いや、3時間確認しなかった")
game1059_kanji_state = srv.experience_index.get("確認") == ["昨日3時間確認しなかった"]
game1059_adjunct_drop_ack = game1059_correct("昨日母と2時間確認しなかった", "いや、3時間確認しなかった")
game1059_adjunct_drop_state = srv.experience_index.get("確認") == ["昨日母と3時間確認しなかった"]
game1059_adjunct_same_ack = game1059_correct("昨日母と2時間確認しなかった", "いや、母と3時間確認しなかった")
game1059_adjunct_same_state = srv.experience_index.get("確認") == ["昨日母と3時間確認しなかった"]
game1059_adjunct_wrong_ack = game1059_correct("昨日母と2時間確認しなかった", "いや、父と3時間確認しなかった")
game1059_adjunct_wrong_state = srv.experience_index.get("確認") == ["昨日母と2時間確認しなかった"]
game1059_clock_ack = game1059_correct("昨日10時に2時間確認しなかった", "いや、3時間確認しなかった")
game1059_clock_state = srv.experience_index.get("確認") == ["昨日10時に3時間確認しなかった"]
game1059_wrong_time_ack = game1059_correct("昨日2時間確認しなかった", "いや、おととい3時間確認しなかった")
game1059_wrong_time_state = srv.experience_index.get("確認") == ["昨日2時間確認しなかった"]
game1059_wrong_action_ack = game1059_correct("昨日2時間確認しなかった", "いや、3時間練習しなかった")
game1059_wrong_action_state = srv.experience_index.get("確認") == ["昨日2時間確認しなかった"]
game1059_count_ack = game1059_correct("昨日2時間確認しなかった", "いや、3回確認しなかった")
game1059_count_state = srv.experience_index.get("確認") == ["昨日2時間確認しなかった"]
game1059_length_ack = game1059_correct("昨日2時間確認しなかった", "いや、20メートル確認しなかった")
game1059_length_state = srv.experience_index.get("確認") == ["昨日2時間確認しなかった"]
game1059_malformed_ack = game1059_correct("昨日2時間確認しなかった", "いや、十十時間確認しなかった")
game1059_malformed_state = srv.experience_index.get("確認") == ["昨日2時間確認しなかった"]
game1059_renshu_ack = game1059_correct("昨日2時間練習しなかった", "いや、3時間練習しなかった")
game1059_renshu_state = srv.experience_index.get("練習") == ["昨日3時間練習しなかった"]
game1059_same_quantity_ack = game1059_correct("昨日2時間確認しなかった", "いや、2時間確認しなかった")
game1059_same_quantity_state = srv.experience_index.get("確認") == ["昨日2時間確認しなかった"]
game1059_reset()
srv.experience_index.update(game1059_saved_index)
srv.knowledge_index.update(game1059_saved_knowledge)
game1059_parse_ok = all((
    srv.negative_duration_quantity_suru_event_parts("確認", "昨日2時間確認しなかった") is not None,
    srv.negative_duration_quantity_suru_event_parts("確認", "昨日確認しなかった") is None,
    srv.negative_duration_quantity_suru_event_parts("確認", "昨日2時間確認した") is None,
))
game1059_ok = (
    game1059_full_state and game1059_bare_state and game1059_polite_state and game1059_polite_old_state and game1059_time_state and game1059_minutes_state and game1059_fullwidth_state and game1059_kanji_state and game1059_adjunct_drop_state and game1059_adjunct_same_state and game1059_adjunct_wrong_state and game1059_clock_state and game1059_wrong_time_state and game1059_wrong_action_state and game1059_count_state and game1059_length_state and game1059_malformed_state and game1059_renshu_state and game1059_same_quantity_state and game1059_parse_ok
    and game1059_new_query == "昨日3時間確認しなかった。" and game1059_positive_query == "昨日3時間確認しなかった。" and game1059_recall == "昨日3時間確認しなかった。"
    and game1059_old_query.startswith("すみません")
    and game1059_full_ack == "はい。" and game1059_bare_ack == "はい。" and game1059_polite_ack == "はい。" and game1059_polite_old_ack == "はい。" and game1059_time_ack == "はい。" and game1059_minutes_ack == "はい。" and game1059_fullwidth_ack == "はい。" and game1059_kanji_ack == "はい。" and game1059_adjunct_drop_ack == "はい。" and game1059_adjunct_same_ack == "はい。" and game1059_clock_ack == "はい。" and game1059_renshu_ack == "はい。"
    and game1059_adjunct_wrong_ack.startswith("すみません") and game1059_wrong_time_ack.startswith("すみません") and game1059_wrong_action_ack.startswith("すみません") and game1059_count_ack.startswith("すみません") and game1059_length_ack.startswith("すみません") and game1059_malformed_ack.startswith("すみません")
)
print("game1059_negative_suru_correction_ok:", game1059_ok)

'''
s=s.replace(marker,fixture+marker,1)
key_marker='''    "game1058_negative_duration_suru_ok": game1058_ok,'''
assert s.count(key_marker)==1
s=s.replace(key_marker,'''    "game1059_negative_suru_correction_ok": game1059_ok,
'''+key_marker,1)
p.write_text(s)
print('fixture1059 inserted')
