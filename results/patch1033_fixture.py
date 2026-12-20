from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
anchor='''#1032 time/adjunct objectless count correction。`いや、昨日5回やった`/`いや、祖母と5回した` は
'''
fixture='''#1033 multi-kanji count。`二十回`/`百回` は single-kanji regex の外で object corruption していた。
# count metadata/count correction にも同じ数値 parser を使う。査収票/測量暗記/測距館は insertion 前 grep 0。
import copy as _copy1033
game1033_saved_index = _copy1033.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
game1033_intrans_write = post("昨日二十回走った")
game1033_intrans_recall = post("走りの経験は？")
game1033_intrans_exact = post("昨日二十回走った？")
game1033_intrans_state = srv.experience_index.get("走り") == ["昨日二十回走った"] and srv.experience_index.get("__counts__", {}).get("昨日二十回走った") == 20 and "二十" not in srv.experience_index and "二" not in srv.experience_index
srv.experience_index.clear()
post("昨日二十回測量暗記した")
game1033_correction_ack = post("いや、二十五回やった")
game1033_correction_recall = post("測量暗記の経験は？")
game1033_correction_state = srv.experience_index.get("測量暗記") == ["昨日二十回測量暗記した"] and srv.experience_index.get("__counts__", {}).get("昨日二十回測量暗記した") == 25 and "二" not in srv.experience_index
srv.experience_index.clear()
game1033_object_write = post("昨日二十回査収票を割った")
game1033_object_recall = post("査収票の経験は？")
game1033_object_state = srv.experience_index.get("査収票") == ["昨日査収票を二十回割った"] and srv.experience_index.get("__counts__", {}).get("昨日査収票を二十回割った") == 20 and "二" not in srv.experience_index
srv.experience_index.clear()
game1033_movement_write = post("昨日二十回測距館に行った")
game1033_movement_recall = post("測距館の経験は？")
game1033_movement_state = srv.experience_index.get("測距館") == ["昨日二十回測距館に行った"] and srv.experience_index.get("__counts__", {}).get("昨日二十回測距館に行った") == 20 and "二" not in srv.experience_index
srv.experience_index.clear()
game1033_drop_write = post("二十回測距館行った")
game1033_drop_recall = post("測距館の経験は？")
game1033_drop_state = srv.experience_index.get("測距館") == ["二十回測距館に行った"] and srv.experience_index.get("__counts__", {}).get("二十回測距館に行った") == 20 and "二十回測距館" not in srv.experience_index
srv.experience_index.clear()
game1033_standalone_ack = post("二十回やった")
game1033_standalone_state = not srv.experience_index
srv.experience_index.clear()
game1033_negative_ack = post("昨日二十回確認しなかった")
game1033_negative_state = not srv.experience_index
srv.experience_index.clear()
game1033_malformed_ack = post("十十回走った")
game1033_zero_ack = post("0回走った")
game1033_invalid_state = not srv.experience_index
game1033_parse_ok = all((
    srv.parse_event_write("二十回走った") == ("走り", "二十回走った"),
    srv.parse_event_write("百回確認した") == ("確認", "百回確認した"),
    srv.parse_event_write("二十回やった") is None,
    srv.parse_event_write_discourse("十十回走った") is None,
    srv.parse_event_write_discourse("0回走った") is None,
    srv.parse_count_text("二十") == 20,
    srv.parse_count_text("十二") == 12,
    srv.parse_count_text("三百二十五") == 325,
    srv.parse_count_text("一万二千三百四十五") == 12345,
    srv.parse_count_text("十十") == 0,
))
srv.experience_index.clear()
srv.experience_index.update(game1033_saved_index)
game1033_ok = (
    game1033_parse_ok
    and game1033_intrans_state and game1033_correction_state and game1033_object_state and game1033_movement_state and game1033_drop_state
    and game1033_standalone_state and game1033_negative_state and game1033_invalid_state
    and game1033_intrans_write == "はい。" and game1033_intrans_recall == "昨日20回走った。" and game1033_intrans_exact == "昨日20回走った。"
    and game1033_correction_ack == "はい。" and game1033_correction_recall == "昨日25回測量暗記した。"
    and game1033_object_write == "はい。" and game1033_object_recall == "昨日査収票を20回割った。"
    and game1033_movement_write == "はい。" and game1033_movement_recall == "昨日測距館に20回行った。"
    and game1033_drop_write == "はい。" and game1033_drop_recall == "測距館に20回行った。"
    and game1033_standalone_ack.startswith("すみません") and game1033_negative_ack.startswith("すみません")
    and game1033_malformed_ack.startswith("すみません") and game1033_zero_ack.startswith("すみません")
)
print("game1033_multikanji_count_ok:", game1033_ok)

'''
assert s.count(anchor)==1
s=s.replace(anchor,fixture+anchor,1)
old='''    "game1032_time_adjunct_count_correction_ok": game1032_ok,
'''
new='''    "game1033_multikanji_count_ok": game1033_ok,
    "game1032_time_adjunct_count_correction_ok": game1032_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture patched')
