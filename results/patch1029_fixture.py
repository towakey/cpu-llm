from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
anchor='''#1028 full-action occurrence-count correction。`いや、5回走った` は independent write ではなく
'''
block='''#1029 count-first dual suru corruption。`7回確認した` の回数は object ではなく quantity。
# drop-wo frame が先に盗むと `7回を確認した` corruption になる。suru frame へ落とす。
# 確認/予約は stem lexicon 固定なので static grep 0 にできないが、照合係/点検票/7回確認/8回予約は insertion 前 grep 0。
import copy as _copy1029
game1029_saved_index = _copy1029.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
game1029_parse_ok = all((
    srv.parse_event_write("昨日7回確認した") == ("確認", "昨日7回確認した"),
    srv.parse_event_write("照合係と7回確認した") == ("確認", "照合係と7回確認した"),
    srv.parse_event_write("昨日8回予約しました") == ("予約", "昨日8回予約しました"),
    srv.parse_event_write("点検票確認した") == ("点検票", "点検票を確認した"),
    srv.parse_event_write("確認した") == ("確認", "確認した"),
))
game1029_ack = post("昨日7回確認した")
game1029_exact = post("昨日7回確認した？")
game1029_bare = post("昨日確認した？")
game1029_count_only = post("7回確認した？")
game1029_recall = post("確認の経験は？")
game1029_state = srv.experience_index.get("確認") == ["昨日7回確認した"] and "7回" not in srv.experience_index and all("7回を" not in event for events in srv.experience_index.values() if isinstance(events, list) for event in events)
srv.experience_index.clear()
game1029_companion_ack = post("照合係と7回確認した")
game1029_companion_recall = post("確認の経験は？")
game1029_companion_state = srv.experience_index.get("確認") == ["照合係と7回確認した"] and "7回" not in srv.experience_index
srv.experience_index.clear()
game1029_reserve_ack = post("昨日8回予約しました")
game1029_reserve_exact = post("昨日8回予約しました？")
game1029_reserve_recall = post("予約の経験は？")
game1029_reserve_state = srv.experience_index.get("予約") == ["昨日8回予約しました"] and "8回" not in srv.experience_index
srv.experience_index.clear()
srv.experience_index.update(game1029_saved_index)
game1029_ok = (
    game1029_parse_ok
    and game1029_state and game1029_companion_state and game1029_reserve_state
    and game1029_ack == "はい。" and game1029_exact == "昨日7回確認した。"
    and game1029_bare == "昨日7回確認した。" and game1029_count_only == "昨日7回確認した。"
    and game1029_recall == "昨日7回確認した。"
    and game1029_companion_ack == "はい。" and game1029_companion_recall == "照合係と7回確認した。"
    and game1029_reserve_ack == "はい。" and game1029_reserve_exact == "昨日8回予約しました。" and game1029_reserve_recall == "昨日8回予約しました。"
)
print("game1029_count_first_dual_suru_ok:", game1029_ok)

'''
assert s.count(anchor)==1
p.write_text(s.replace(anchor,block+anchor,1))
print('fixture patched')
