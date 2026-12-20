from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
anchor='''#1030 objectless count+する correction。`いや、5回した` は `5回だけ` と同じ count correction。
'''
block='''#1031 objectless count+やった correction。`いや、5回やった` も bare-count correction。
# standalone は activity topic がなく object count corruption になるため honest fallback。
# 検査票は insertion 前 grep 0。
import copy as _copy1031
game1031_saved_index = _copy1031.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("昨日3回走った")
game1031_ack = post("いや、5回やった")
game1031_recall = post("走りの経験は？")
game1031_exact = post("昨日5回走った？")
game1031_state = srv.experience_index.get("走り") == ["昨日3回走った"] and srv.experience_index.get("__counts__", {}).get("昨日3回走った") == 5 and "5回" not in srv.experience_index and "1" not in srv.experience_index
srv.experience_index.clear()
post("昨日3回走った")
game1031_polite_ack = post("いや、5回やりました")
game1031_polite_recall = post("走りの経験は？")
game1031_polite_state = srv.experience_index.get("__counts__", {}).get("昨日3回走った") == 5 and "5回" not in srv.experience_index
srv.experience_index.clear()
game1031_standalone_ack = post("5回やった")
game1031_standalone_state = not srv.experience_index
game1031_parse_ok = all((
    srv.parse_event_write("5回やった") is None,
    srv.parse_event_write("昨日5回やった") is None,
    srv.parse_event_write("母と5回やった") is None,
    srv.parse_event_write("10回やりました") is None,
    srv.parse_event_write("５回やった") is None,
    srv.parse_event_write("検査票やった") == ("検査票", "検査票をやった"),
    srv.parse_event_write("5回確認した") == ("確認", "5回確認した"),
    bool(srv.BARE_COUNT_CORRECTION_RE.fullmatch("5回やった")),
    bool(srv.BARE_COUNT_CORRECTION_RE.fullmatch("5回やりました")),
    not srv.BARE_COUNT_CORRECTION_RE.fullmatch("５回やった"),
))
srv.experience_index.clear()
srv.experience_index.update(game1031_saved_index)
game1031_ok = (
    game1031_parse_ok
    and game1031_state and game1031_polite_state and game1031_standalone_state
    and game1031_ack == "はい。" and game1031_recall == "昨日5回走った。" and game1031_exact == "昨日5回走った。"
    and game1031_polite_ack == "はい。" and game1031_polite_recall == "昨日5回走った。"
    and game1031_standalone_ack.startswith("すみません")
)
print("game1031_objectless_count_yaru_ok:", game1031_ok)

'''
assert s.count(anchor)==1
s=s.replace(anchor,block+anchor,1)
old='''    "game1030_objectless_count_suru_ok": game1030_ok,
'''
new='''    "game1031_objectless_count_yaru_ok": game1031_ok,
    "game1030_objectless_count_suru_ok": game1030_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture patched')
