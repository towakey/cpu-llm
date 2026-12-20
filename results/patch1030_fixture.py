from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
anchor='''#1029 count-first dual suru corruption。`7回確認した` の回数は object ではなく quantity。
'''
block='''#1030 objectless count+する correction。`いや、5回した` は `5回だけ` と同じ count correction。
# standalone `5回した` は activity topic がなく `5を回した` corruption になるため honest fallback。
# 照合暗記/陶器皿/観測館は insertion 前 grep 0。
import copy as _copy1030
game1030_saved_index = _copy1030.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("昨日3回走った")
game1030_intrans_ack = post("いや、5回した")
game1030_intrans_recall = post("走りの経験は？")
game1030_intrans_exact = post("昨日5回走った？")
game1030_intrans_state = srv.experience_index.get("走り") == ["昨日3回走った"] and srv.experience_index.get("__counts__", {}).get("昨日3回走った") == 5 and "5" not in srv.experience_index and "5を回した" not in srv.experience_index.get("__counts__", {})
srv.experience_index.clear()
post("昨日3回照合暗記した")
game1030_suru_ack = post("いや、5回しました")
game1030_suru_recall = post("照合暗記の経験は？")
game1030_suru_state = srv.experience_index.get("照合暗記") == ["昨日3回照合暗記した"] and srv.experience_index.get("__counts__", {}).get("昨日3回照合暗記した") == 5 and "5" not in srv.experience_index
srv.experience_index.clear()
post("昨日3回陶器皿を割った")
game1030_object_ack = post("いや、5回した")
game1030_object_recall = post("陶器皿の経験は？")
game1030_object_state = srv.experience_index.get("陶器皿") == ["昨日3回陶器皿を割った"] and srv.experience_index.get("__counts__", {}).get("昨日3回陶器皿を割った") == 5 and "5" not in srv.experience_index
srv.experience_index.clear()
post("昨日3回観測館に行った")
game1030_movement_ack = post("いや、5回した")
game1030_movement_recall = post("観測館の経験は？")
game1030_movement_state = srv.experience_index.get("観測館") == ["昨日3回観測館に行った"] and srv.experience_index.get("__counts__", {}).get("昨日3回観測館に行った") == 5 and "5" not in srv.experience_index
srv.experience_index.clear()
post("昨日3回走った")
game1030_time_ack = post("いや、昨日5回した")
game1030_time_recall = post("走りの経験は？")
game1030_time_state = srv.experience_index.get("__counts__", {}).get("昨日3回走った") == 3 and "5" not in srv.experience_index
srv.experience_index.clear()
game1030_standalone_ack = post("5回した")
game1030_standalone_state = not srv.experience_index
game1030_parse_ok = all((
    srv.parse_event_write("5回した") is None,
    srv.parse_event_write("昨日5回した") is None,
    srv.parse_event_write("母と5回した") is None,
    srv.parse_event_write("10回しました") is None,
    srv.parse_event_write("５回した") is None,
    bool(srv.BARE_COUNT_CORRECTION_RE.fullmatch("5回した")),
    bool(srv.BARE_COUNT_CORRECTION_RE.fullmatch("5回しました")),
    bool(srv.BARE_COUNT_CORRECTION_RE.fullmatch("5回だけ")),
    not srv.BARE_COUNT_CORRECTION_RE.fullmatch("3時間した"),
))
srv.experience_index.clear()
srv.experience_index.update(game1030_saved_index)
game1030_ok = (
    game1030_parse_ok
    and game1030_intrans_state and game1030_suru_state and game1030_object_state and game1030_movement_state and game1030_time_state and game1030_standalone_state
    and game1030_intrans_ack == "はい。" and game1030_intrans_recall == "昨日5回走った。" and game1030_intrans_exact == "昨日5回走った。"
    and game1030_suru_ack == "はい。" and game1030_suru_recall == "昨日5回照合暗記した。"
    and game1030_object_ack == "はい。" and game1030_object_recall == "昨日陶器皿を5回割った。"
    and game1030_movement_ack == "はい。" and game1030_movement_recall == "昨日観測館に5回行った。"
    and game1030_time_ack.startswith("すみません") and game1030_time_recall == "昨日3回走った。"
    and game1030_standalone_ack.startswith("すみません")
)
print("game1030_objectless_count_suru_ok:", game1030_ok)

'''
assert s.count(anchor)==1
s=s.replace(anchor,block+anchor,1)
old='''    "game1029_count_first_dual_suru_ok": game1029_ok,
'''
new='''    "game1030_objectless_count_suru_ok": game1030_ok,
    "game1029_count_first_dual_suru_ok": game1029_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture patched')
