from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
anchor='''#1033 multi-kanji count。`二十回`/`百回` は single-kanji regex の外で object corruption していた。
'''
fixture='''#1034 fullwidth count。`２回`/`２０回` は fake object/topic fusion corruption だった。
# count metadata に揃え、negative count は unsupported scope のまま honest fallback。検収票/検査暗記/測量館は insertion 前 grep 0。
import copy as _copy1034
game1034_saved_index = _copy1034.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
game1034_intrans_write = post("昨日２回走った")
game1034_intrans_exact = post("昨日２回走った？")
game1034_intrans_ascii_exact = post("昨日2回走った？")
game1034_intrans_recall = post("走りの経験は？")
game1034_intrans_state = srv.experience_index.get("走り") == ["昨日２回走った"] and srv.experience_index.get("__counts__", {}).get("昨日２回走った") == 2 and "２回" not in srv.experience_index
srv.experience_index.clear()
post("昨日２回検査暗記した")
game1034_full_correction_ack = post("いや、３回検査暗記した")
game1034_full_correction_recall = post("検査暗記の経験は？")
game1034_full_correction_state = srv.experience_index.get("検査暗記") == ["昨日２回検査暗記した"] and srv.experience_index.get("__counts__", {}).get("昨日２回検査暗記した") == 3 and "２回" not in srv.experience_index
srv.experience_index.clear()
post("昨日2回走った")
game1034_mixed_ack = post("いや、３回した")
game1034_mixed_recall = post("走りの経験は？")
game1034_mixed_state = srv.experience_index.get("__counts__", {}).get("昨日2回走った") == 3 and len(srv.experience_index.get("走り", [])) == 1
srv.experience_index.clear()
post("昨日２回走った")
game1034_bare_ack = post("いや、３回だけ")
game1034_bare_recall = post("走りの経験は？")
game1034_bare_state = srv.experience_index.get("__counts__", {}).get("昨日２回走った") == 3 and len(srv.experience_index.get("走り", [])) == 1
srv.experience_index.clear()
game1034_object_write = post("昨日２０回検収票を割った")
game1034_object_recall = post("検収票の経験は？")
game1034_object_state = srv.experience_index.get("検収票") == ["昨日検収票を２０回割った"] and srv.experience_index.get("__counts__", {}).get("昨日検収票を２０回割った") == 20 and "２０回検収票" not in srv.experience_index
srv.experience_index.clear()
game1034_movement_write = post("昨日２回測量館に行った")
game1034_movement_recall = post("測量館の経験は？")
game1034_movement_state = srv.experience_index.get("測量館") == ["昨日２回測量館に行った"] and srv.experience_index.get("__counts__", {}).get("昨日２回測量館に行った") == 2 and "２回測量館" not in srv.experience_index
srv.experience_index.clear()
game1034_drop_write = post("２回測量館行った")
game1034_drop_recall = post("測量館の経験は？")
game1034_drop_state = srv.experience_index.get("測量館") == ["２回測量館に行った"] and srv.experience_index.get("__counts__", {}).get("２回測量館に行った") == 2 and "２回測量館" not in srv.experience_index
srv.experience_index.clear()
game1034_standalone_ack = post("２回やった")
game1034_standalone_state = not srv.experience_index
srv.experience_index.clear()
game1034_negative_ack = post("昨日２回確認しなかった")
game1034_negative_state = not srv.experience_index
srv.experience_index.clear()
game1034_zero_ack = post("０回走った")
game1034_zero_state = not srv.experience_index
game1034_parse_ok = all((
    srv.parse_event_write("２回走った") == ("走り", "２回走った"),
    srv.parse_event_write("２０回確認した") == ("確認", "２０回確認した"),
    srv.parse_event_write("２回やった") is None,
    srv.parse_event_write("昨日２回確認しなかった") is None,
    srv.count_quantity_value("２０回") == 20,
    srv.count_quantity_value("２５回") == 25,
    bool(srv.BARE_COUNT_CORRECTION_RE.fullmatch("２回だけ")),
))
srv.experience_index.clear()
srv.experience_index.update(game1034_saved_index)
game1034_ok = (
    game1034_parse_ok
    and game1034_intrans_state and game1034_full_correction_state and game1034_mixed_state and game1034_bare_state
    and game1034_object_state and game1034_movement_state and game1034_drop_state
    and game1034_standalone_state and game1034_negative_state and game1034_zero_state
    and game1034_intrans_write == "はい。" and game1034_intrans_exact == "昨日2回走った。" and game1034_intrans_ascii_exact == "昨日2回走った。" and game1034_intrans_recall == "昨日2回走った。"
    and game1034_full_correction_ack == "はい。" and game1034_full_correction_recall == "昨日3回検査暗記した。"
    and game1034_mixed_ack == "はい。" and game1034_mixed_recall == "昨日3回走った。"
    and game1034_bare_ack == "はい。" and game1034_bare_recall == "昨日3回走った。"
    and game1034_object_write == "はい。" and game1034_object_recall == "昨日検収票を20回割った。"
    and game1034_movement_write == "はい。" and game1034_movement_recall == "昨日測量館に2回行った。"
    and game1034_drop_write == "はい。" and game1034_drop_recall == "測量館に2回行った。"
    and game1034_standalone_ack.startswith("すみません") and game1034_negative_ack.startswith("すみません") and game1034_zero_ack.startswith("すみません")
)
print("game1034_fullwidth_count_ok:", game1034_ok)

'''
assert s.count(anchor)==1
s=s.replace(anchor,fixture+anchor,1)
old='''    "game1033_multikanji_count_ok": game1033_ok,
'''
new='''    "game1034_fullwidth_count_ok": game1034_ok,
    "game1033_multikanji_count_ok": game1033_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture patched')
