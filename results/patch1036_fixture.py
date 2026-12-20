from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
anchor='''#1035 multi-kanji/fullwidth length quantity。`二十メートル`/`２０メートル` は digit split
'''
fixture='''#1036 objectless suru length quantity。`20メートル確認した` は dual stem が drop-wo に
# 奪われて digit object 化していた。`やった` は activity topic がないので honest fallback、negative
# length suru は unsupported scope のまま honest fallback。照準点検は insertion 前 grep 0。
# 確認は fixed stem lexicon noun で static grep 0 にできない既存例外。
import copy as _copy1036
game1036_saved_index = _copy1036.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
game1036_write = post("昨日20メートル確認した")
game1036_exact = post("昨日20メートル確認した？")
game1036_bare = post("昨日確認した？")
game1036_recall = post("確認の経験は？")
game1036_state = srv.experience_index.get("確認") == ["昨日20メートル確認した"] and "2" not in srv.experience_index and "20メートル" not in srv.experience_index
srv.experience_index.clear()
game1036_kanji_write = post("昨日二十メートル確認した")
game1036_kanji_recall = post("確認の経験は？")
game1036_kanji_state = srv.experience_index.get("確認") == ["昨日二十メートル確認した"] and "二" not in srv.experience_index and "二十" not in srv.experience_index
srv.experience_index.clear()
game1036_fullwidth_write = post("昨日２０メートル確認した")
game1036_fullwidth_ascii_exact = post("昨日20メートル確認した？")
game1036_fullwidth_recall = post("確認の経験は？")
game1036_fullwidth_state = srv.experience_index.get("確認") == ["昨日２０メートル確認した"] and "２" not in srv.experience_index
srv.experience_index.clear()
post("昨日20メートル照準点検した")
game1036_nondual_correction_ack = post("いや、25メートル照準点検した")
game1036_nondual_correction_recall = post("照準点検の経験は？")
game1036_nondual_correction_state = srv.experience_index.get("照準点検") == ["昨日25メートル照準点検した"] and len(srv.experience_index.get("__order__", [])) == 1
srv.experience_index.clear()
post("昨日20メートル確認した")
game1036_correction_ack = post("いや、二十五メートル確認した")
game1036_correction_recall = post("確認の経験は？")
game1036_correction_state = srv.experience_index.get("確認") == ["昨日二十五メートル確認した"] and len(srv.experience_index.get("__order__", [])) == 1
srv.experience_index.clear()
post("昨日20メートル確認した")
game1036_polite_correction_ack = post("いや、25メートル確認しました")
game1036_polite_correction_recall = post("確認の経験は？")
game1036_polite_correction_state = srv.experience_index.get("確認") == ["昨日25メートル確認した"] and len(srv.experience_index.get("__order__", [])) == 1
srv.experience_index.clear()
post("昨日20メートル確認した")
game1036_time_correction_ack = post("いや、昨日25メートル確認した")
game1036_time_correction_recall = post("確認の経験は？")
game1036_time_correction_state = srv.experience_index.get("確認") == ["昨日25メートル確認した"] and len(srv.experience_index.get("__order__", [])) == 1
srv.experience_index.clear()
post("昨日母と20メートル確認した")
game1036_adjunct_correction_ack = post("いや、母と25メートル確認した")
game1036_adjunct_correction_recall = post("確認の経験は？")
game1036_adjunct_correction_state = srv.experience_index.get("確認") == ["昨日母と25メートル確認した"] and len(srv.experience_index.get("__order__", [])) == 1
srv.experience_index.clear()
post("昨日母と20メートル確認した")
game1036_adjunct_inherit_ack = post("いや、25メートル確認した")
game1036_adjunct_inherit_recall = post("確認の経験は？")
game1036_adjunct_inherit_state = srv.experience_index.get("確認") == ["昨日母と25メートル確認した"] and len(srv.experience_index.get("__order__", [])) == 1
srv.experience_index.clear()
game1036_negative_ack = post("昨日20メートル確認しなかった")
game1036_negative_state = not srv.experience_index
srv.experience_index.clear()
game1036_negative_polite_ack = post("昨日20メートル確認しませんでした")
game1036_negative_polite_state = not srv.experience_index
srv.experience_index.clear()
game1036_yaru_ack = post("20メートルやった")
game1036_yaru_state = not srv.experience_index
srv.experience_index.clear()
game1036_malformed_ack = post("十十メートル確認した")
game1036_malformed_state = not srv.experience_index
game1036_parse_ok = all((
    srv.parse_event_write("20メートル確認した") == ("確認", "20メートル確認した"),
    srv.parse_event_write("昨日二十メートル確認しました") == ("確認", "昨日二十メートル確認しました"),
    srv.parse_event_write("昨日２０メートル予約した") == ("予約", "昨日２０メートル予約した"),
    srv.parse_event_write("昨日20メートル照準点検した") == ("照準点検", "昨日20メートル照準点検した"),
    srv.parse_event_write("20メートルやった") is None,
    srv.parse_event_write("昨日20メートル確認しなかった") is None,
    srv.parse_event_write("昨日20メートル確認しませんでした") is None,
    srv.parse_event_write_discourse("十十メートル確認した") is None,
    srv.suru_event_action_parts("確認", "昨日母と20メートル確認した") == ("母と20メートル", "した"),
))
srv.experience_index.clear()
srv.experience_index.update(game1036_saved_index)
game1036_ok = (
    game1036_parse_ok
    and game1036_state and game1036_kanji_state and game1036_fullwidth_state
    and game1036_nondual_correction_state and game1036_correction_state and game1036_polite_correction_state and game1036_time_correction_state
    and game1036_adjunct_correction_state and game1036_adjunct_inherit_state
    and game1036_negative_state and game1036_negative_polite_state and game1036_yaru_state and game1036_malformed_state
    and game1036_write == "はい。" and game1036_exact == "昨日20メートル確認した。" and game1036_bare == "昨日20メートル確認した。" and game1036_recall == "昨日20メートル確認した。"
    and game1036_kanji_write == "はい。" and game1036_kanji_recall == "昨日二十メートル確認した。"
    and game1036_fullwidth_write == "はい。" and game1036_fullwidth_ascii_exact == "昨日２０メートル確認した。" and game1036_fullwidth_recall == "昨日２０メートル確認した。"
    and game1036_nondual_correction_ack == "はい。" and game1036_nondual_correction_recall == "昨日25メートル照準点検した。"
    and game1036_correction_ack == "はい。" and game1036_correction_recall == "昨日二十五メートル確認した。"
    and game1036_polite_correction_ack == "はい。" and game1036_polite_correction_recall == "昨日25メートル確認した。"
    and game1036_time_correction_ack == "はい。" and game1036_time_correction_recall == "昨日25メートル確認した。"
    and game1036_adjunct_correction_ack == "はい。" and game1036_adjunct_correction_recall == "昨日母と25メートル確認した。"
    and game1036_adjunct_inherit_ack == "はい。" and game1036_adjunct_inherit_recall == "昨日母と25メートル確認した。"
    and game1036_negative_ack.startswith("すみません") and game1036_negative_polite_ack.startswith("すみません") and game1036_yaru_ack.startswith("すみません") and game1036_malformed_ack.startswith("すみません")
)
print("game1036_suru_length_quantity_ok:", game1036_ok)

'''
assert s.count(anchor)==1
s=s.replace(anchor,fixture+anchor,1)
res_anchor='''    "game1035_length_notation_quantity_ok": game1035_ok,
'''
assert s.count(res_anchor)==1
s=s.replace(res_anchor,'    "game1036_suru_length_quantity_ok": game1036_ok,\n'+res_anchor,1)
p.write_text(s)
print('fixture inserted')
