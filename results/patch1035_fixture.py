from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
anchor='''#1034 fullwidth count。`２回`/`２０回` は fake object/topic fusion corruption だった。
'''
fixture='''#1035 multi-kanji/fullwidth length quantity。`二十メートル`/`２０メートル` は digit split
# や topic fusion corruption だった。length unit に限り数値表記を正規化し、positive/negative/correction
# lifecycle を既存 length quantity scope へ載せる。測距紐/測量塔は insertion 前 grep 0。
import copy as _copy1035
game1035_saved_index = _copy1035.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
game1035_intrans_write = post("昨日二十メートル泳いだ")
game1035_intrans_exact = post("昨日二十メートル泳いだ？")
game1035_intrans_ascii_exact = post("昨日20メートル泳いだ？")
game1035_intrans_bare = post("昨日泳いだ？")
game1035_intrans_recall = post("泳ぎの経験は？")
game1035_intrans_state = srv.experience_index.get("泳ぎ") == ["昨日二十メートル泳いだ"] and "二" not in srv.experience_index and "二十" not in srv.experience_index
srv.experience_index.clear()
post("昨日二十メートル泳いだ")
game1035_correction_ack = post("いや、二十五メートル泳いだ")
game1035_correction_recall = post("泳ぎの経験は？")
game1035_correction_state = srv.experience_index.get("泳ぎ") == ["昨日二十五メートル泳いだ"] and len(srv.experience_index.get("__order__", [])) == 1
srv.experience_index.clear()
post("昨日二十メートル泳いだ")
game1035_bare_correction_ack = post("いや、二十五メートルだけ")
game1035_bare_correction_recall = post("泳ぎの経験は？")
game1035_bare_correction_state = srv.experience_index.get("泳ぎ") == ["昨日二十五メートル泳いだ"] and len(srv.experience_index.get("__order__", [])) == 1
srv.experience_index.clear()
game1035_fullwidth_write = post("昨日２０メートル泳いだ")
game1035_fullwidth_exact = post("昨日２０メートル泳いだ？")
game1035_fullwidth_ascii_exact = post("昨日20メートル泳いだ？")
game1035_fullwidth_kanji_exact = post("昨日二十メートル泳いだ？")
game1035_fullwidth_state = srv.experience_index.get("泳ぎ") == ["昨日２０メートル泳いだ"] and "２０メートル" not in srv.experience_index
srv.experience_index.clear()
post("昨日２０メートル泳いだ")
game1035_mixed_correction_ack = post("いや、20メートル泳いだ")
game1035_mixed_correction_recall = post("泳ぎの経験は？")
game1035_mixed_correction_state = srv.experience_index.get("泳ぎ") == ["昨日20メートル泳いだ"] and len(srv.experience_index.get("__order__", [])) == 1
srv.experience_index.clear()
game1035_object_write = post("昨日測距紐を二十メートル買った")
game1035_object_exact = post("昨日測距紐を二十メートル買った？")
game1035_object_bare = post("昨日測距紐を買った？")
game1035_object_recall = post("測距紐の経験は？")
game1035_object_state = srv.experience_index.get("測距紐") == ["昨日測距紐を二十メートル買った"] and "二" not in srv.experience_index and "二十" not in srv.experience_index
srv.experience_index.clear()
post("昨日測距紐を二十メートル買った")
game1035_object_correction_ack = post("いや、二十五メートル買った")
game1035_object_correction_recall = post("測距紐の経験は？")
game1035_object_correction_state = srv.experience_index.get("測距紐") == ["昨日測距紐を二十五メートル買った"] and len(srv.experience_index.get("__order__", [])) == 1
srv.experience_index.clear()
game1035_movement_write = post("昨日二十メートル測量塔に行った")
game1035_movement_exact = post("昨日二十メートル測量塔に行った？")
game1035_movement_bare = post("昨日測量塔に行った？")
game1035_movement_recall = post("測量塔の経験は？")
game1035_movement_state = srv.experience_index.get("測量塔") == ["昨日二十メートル測量塔に行った"] and "二十メートル測量塔" not in srv.experience_index and "二" not in srv.experience_index
srv.experience_index.clear()
game1035_negative_write = post("昨日二十メートル泳がなかった")
game1035_negative_exact = post("昨日二十メートル泳がなかった？")
game1035_negative_ascii_exact = post("昨日20メートル泳がなかった？")
game1035_negative_positive_same = post("昨日二十メートル泳いだ？")
game1035_negative_bare = post("昨日泳がなかった？")
game1035_negative_wrong_quantity = post("昨日二十五メートル泳がなかった？")
game1035_negative_state = srv.experience_index.get("泳ぎ") == ["昨日二十メートル泳がなかった"] and "二" not in srv.experience_index
srv.experience_index.clear()
post("昨日二十メートル泳がなかった")
game1035_negative_correction_ack = post("いや、二十五メートル泳がなかった")
game1035_negative_correction_recall = post("泳ぎの経験は？")
game1035_negative_correction_state = srv.experience_index.get("泳ぎ") == ["昨日二十五メートル泳がなかった"] and len(srv.experience_index.get("__order__", [])) == 1
srv.experience_index.clear()
post("昨日二十メートル泳がなかった")
game1035_polarity_correction_ack = post("いや、二十メートル泳いだ")
game1035_polarity_correction_recall = post("泳ぎの経験は？")
game1035_polarity_correction_state = srv.experience_index.get("泳ぎ") == ["昨日二十メートル泳いだ"] and len(srv.experience_index.get("__order__", [])) == 1
srv.experience_index.clear()
game1035_malformed_ack = post("十十メートル泳いだ")
game1035_malformed_state = not srv.experience_index
game1035_parse_ok = all((
    srv.parse_event_write("二十メートル泳いだ") == ("泳ぎ", "二十メートル泳いだ"),
    srv.parse_event_write("昨日二十メートル泳がなかった") == ("泳ぎ", "昨日二十メートル泳がなかった"),
    srv.parse_event_write("２０メートル泳いだ") == ("泳ぎ", "２０メートル泳いだ"),
    srv.parse_event_write("昨日測距紐を２０メートル買った") == ("測距紐", "昨日測距紐を２０メートル買った"),
    srv.parse_event_write_discourse("十十メートル泳いだ") is None,
    srv.length_quantity_scope_key("二十メートル") == srv.length_quantity_scope_key("20メートル") == srv.length_quantity_scope_key("２０メートル"),
    srv.length_quantity_scope_key("百センチ") == srv.length_quantity_scope_key("100センチメートル"),
    srv.length_quantity_scope_key("20メートル") != srv.length_quantity_scope_key("25メートル"),
))
srv.experience_index.clear()
srv.experience_index.update(game1035_saved_index)
game1035_ok = (
    game1035_parse_ok
    and game1035_intrans_state and game1035_correction_state and game1035_bare_correction_state and game1035_fullwidth_state and game1035_mixed_correction_state
    and game1035_object_state and game1035_object_correction_state and game1035_movement_state
    and game1035_negative_state and game1035_negative_correction_state and game1035_polarity_correction_state and game1035_malformed_state
    and game1035_intrans_write == "はい。" and game1035_intrans_exact == "昨日二十メートル泳いだ。" and game1035_intrans_ascii_exact == "昨日二十メートル泳いだ。"
    and game1035_intrans_bare == "昨日二十メートル泳いだ。" and game1035_intrans_recall == "昨日二十メートル泳いだ。"
    and game1035_correction_ack == "はい。" and game1035_correction_recall == "昨日二十五メートル泳いだ。"
    and game1035_bare_correction_ack == "はい。" and game1035_bare_correction_recall == "昨日二十五メートル泳いだ。"
    and game1035_fullwidth_write == "はい。" and game1035_fullwidth_exact == "昨日２０メートル泳いだ。" and game1035_fullwidth_ascii_exact == "昨日２０メートル泳いだ。" and game1035_fullwidth_kanji_exact == "昨日２０メートル泳いだ。"
    and game1035_mixed_correction_ack == "はい。" and game1035_mixed_correction_recall == "昨日20メートル泳いだ。"
    and game1035_object_write == "はい。" and game1035_object_exact == "昨日測距紐を二十メートル買った。" and game1035_object_bare == "昨日測距紐を二十メートル買った。" and game1035_object_recall == "昨日測距紐を二十メートル買った。"
    and game1035_object_correction_ack == "はい。" and game1035_object_correction_recall == "昨日測距紐を二十五メートル買った。"
    and game1035_movement_write == "はい。" and game1035_movement_exact == "昨日二十メートル測量塔に行った。" and game1035_movement_bare == "昨日二十メートル測量塔に行った。" and game1035_movement_recall == "昨日二十メートル測量塔に行った。"
    and game1035_negative_write == "はい。" and game1035_negative_exact == "昨日二十メートル泳がなかった。" and game1035_negative_ascii_exact == "昨日二十メートル泳がなかった。"
    and game1035_negative_positive_same == "昨日二十メートル泳がなかった。" and game1035_negative_bare.startswith("すみません") and game1035_negative_wrong_quantity.startswith("すみません")
    and game1035_negative_correction_ack == "はい。" and game1035_negative_correction_recall == "昨日二十五メートル泳がなかった。"
    and game1035_polarity_correction_ack == "はい。" and game1035_polarity_correction_recall == "昨日二十メートル泳いだ。"
    and game1035_malformed_ack.startswith("すみません")
)
print("game1035_length_notation_quantity_ok:", game1035_ok)

'''
assert s.count(anchor)==1
s=s.replace(anchor,fixture+anchor,1)
res_anchor='''    "game1034_fullwidth_count_ok": game1034_ok,
'''
assert s.count(res_anchor)==1
s=s.replace(res_anchor,'    "game1035_length_notation_quantity_ok": game1035_ok,\n'+res_anchor,1)
p.write_text(s)
print('fixture inserted')
