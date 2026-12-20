from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1057 suru quantity correction lifecycle。both-quantity duration replacement + addition/removal。'''
assert s.count(marker)==1
fixture='''#1058 negative duration suru write/exact scope。#1049 object/#1046 intransitiveと同じ
# narrow exact scope semantics。確認/練習は fixed stem lexicon nounで static grep 0にできない既存例外。
import copy as _copy1058
game1058_saved_index = _copy1058.deepcopy(dict(srv.experience_index))
game1058_saved_knowledge = _copy1058.deepcopy(dict(srv.knowledge_index))

def game1058_reset():
    srv.experience_index.clear()
    srv.knowledge_index.clear()

def game1058_write(text):
    game1058_reset()
    return post(text)

game1058_reset()
game1058_write_ack = post("昨日2時間確認しなかった")
game1058_write_state = srv.experience_index.get("確認") == ["昨日2時間確認しなかった"]
game1058_exact_query = post("昨日2時間確認しなかった？")
game1058_bare_negative_query = post("昨日確認しなかった？")
game1058_diff_quantity_query = post("昨日3時間確認しなかった？")
game1058_bare_positive_query = post("昨日確認した？")
game1058_same_positive_query = post("昨日2時間確認した？")
game1058_recall = post("確認の経験は？")
game1058_polite_ack = game1058_write("昨日2時間確認しませんでした")
game1058_polite_state = srv.experience_index.get("確認") == ["昨日2時間確認しませんでした"]
game1058_polite_cross_query = post("昨日2時間確認しなかった？")
game1058_kanji_ack = game1058_write("昨日二時間確認しなかった")
game1058_kanji_state = srv.experience_index.get("確認") == ["昨日二時間確認しなかった"]
game1058_kanji_cross_query = post("昨日2時間確認しなかった？")
game1058_fullwidth_ack = game1058_write("昨日２時間確認しなかった")
game1058_fullwidth_state = srv.experience_index.get("確認") == ["昨日２時間確認しなかった"]
game1058_fullwidth_cross_query = post("昨日2時間確認しなかった？")
game1058_minutes_ack = game1058_write("昨日30分確認しなかった")
game1058_minutes_state = srv.experience_index.get("確認") == ["昨日30分確認しなかった"]
game1058_minutes_query = post("昨日30分確認しなかった？")
game1058_half_ack = game1058_write("昨日3時間半確認しなかった")
game1058_half_state = srv.experience_index.get("確認") == ["昨日3時間半確認しなかった"]
game1058_half_query = post("昨日3時間半確認しなかった？")
game1058_clock_ack = game1058_write("昨日10時に2時間確認しなかった")
game1058_clock_state = srv.experience_index.get("確認") == ["昨日10時に2時間確認しなかった"]
game1058_clock_query = post("昨日10時に2時間確認しなかった？")
game1058_adjunct_ack = game1058_write("昨日母と2時間確認しなかった")
game1058_adjunct_state = srv.experience_index.get("確認") == ["昨日母と2時間確認しなかった"]
game1058_adjunct_exact_query = post("昨日母と2時間確認しなかった？")
game1058_adjunct_positive_query = post("昨日母と2時間確認した？")
game1058_timeless_ack = game1058_write("2時間確認しなかった")
game1058_timeless_state = srv.experience_index.get("確認") == ["2時間確認しなかった"]
game1058_timeless_query = post("2時間確認しなかった？")
game1058_renshu_ack = game1058_write("昨日2時間練習しなかった")
game1058_renshu_state = srv.experience_index.get("練習") == ["昨日2時間練習しなかった"]
game1058_length_ack = game1058_write("昨日20メートル確認しなかった")
game1058_length_state = not srv.experience_index.get("確認")
game1058_count_ack = game1058_write("昨日3回確認しなかった")
game1058_count_state = not srv.experience_index.get("確認")
game1058_counter_ack = game1058_write("昨日2個確認しなかった")
game1058_counter_state = not srv.experience_index.get("確認")
game1058_malformed_ack = game1058_write("昨日十十時間確認しなかった")
game1058_malformed_state = not srv.experience_index.get("確認")
game1058_reset()
srv.experience_index.update(game1058_saved_index)
srv.knowledge_index.update(game1058_saved_knowledge)
game1058_parse_ok = all((
    srv.parse_event_write("昨日2時間確認しなかった") == ("確認", "昨日2時間確認しなかった"),
    srv.parse_event_write("昨日20メートル確認しなかった") is None,
    srv.parse_event_write("昨日3回確認しなかった") is None,
))
game1058_ok = (
    game1058_write_state and game1058_polite_state and game1058_kanji_state and game1058_fullwidth_state and game1058_minutes_state and game1058_half_state and game1058_clock_state and game1058_adjunct_state and game1058_timeless_state and game1058_renshu_state and game1058_length_state and game1058_count_state and game1058_counter_state and game1058_malformed_state and game1058_parse_ok
    and game1058_exact_query == "昨日2時間確認しなかった。" and game1058_same_positive_query == "昨日2時間確認しなかった。" and game1058_recall == "昨日2時間確認しなかった。" and game1058_polite_cross_query == "昨日2時間確認しませんでした。" and game1058_kanji_cross_query == "昨日二時間確認しなかった。" and game1058_fullwidth_cross_query == "昨日２時間確認しなかった。" and game1058_minutes_query == "昨日30分確認しなかった。" and game1058_half_query == "昨日3時間半確認しなかった。" and game1058_clock_query == "昨日10時に2時間確認しなかった。" and game1058_adjunct_exact_query == "昨日母と2時間確認しなかった。" and game1058_adjunct_positive_query == "昨日母と2時間確認しなかった。" and game1058_timeless_query == "2時間確認しなかった。"
    and game1058_bare_negative_query.startswith("すみません") and game1058_diff_quantity_query.startswith("すみません") and game1058_bare_positive_query.startswith("すみません")
    and game1058_write_ack == "はい。" and game1058_polite_ack == "はい。" and game1058_kanji_ack == "はい。" and game1058_fullwidth_ack == "はい。" and game1058_minutes_ack == "はい。" and game1058_half_ack == "はい。" and game1058_clock_ack == "はい。" and game1058_adjunct_ack == "はい。" and game1058_timeless_ack == "はい。" and game1058_renshu_ack == "はい。"
    and game1058_length_ack.startswith("すみません") and game1058_count_ack.startswith("すみません") and game1058_counter_ack.startswith("すみません") and game1058_malformed_ack.startswith("すみません")
)
print("game1058_negative_duration_suru_ok:", game1058_ok)

'''
s=s.replace(marker,fixture+marker,1)
key_marker='''    "game1057_suru_quantity_correction_ok": game1057_ok,'''
assert s.count(key_marker)==1
s=s.replace(key_marker,'''    "game1058_negative_duration_suru_ok": game1058_ok,
'''+key_marker,1)
p.write_text(s)
print('fixture1058 inserted')
