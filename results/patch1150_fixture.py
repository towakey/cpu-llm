from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1149 日間/週間 duration unit+bare N日 fake object guard。'''
new='''#1150 negative長期duration fake object guard。negative intransitive frameはquantity slot無しで
# `昨日3日間走らなかった`が`3日間を` fake object corrupt——honest-None化。走り/映画は確立済み。
import copy as _copy1150
game1150_saved_index = _copy1150.deepcopy(dict(srv.experience_index))
game1150_saved_knowledge = _copy1150.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1150_neg = post("昨日3日間走らなかった")
game1150_neg_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1150_pos = post("3日間走った")
game1150_pos_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1150_hneg = post("昨日3時間走らなかった")
game1150_hneg_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1150_saved_index)
srv.knowledge_index.update(game1150_saved_knowledge)
game1150_ok = all((
    game1150_neg != "はい。",
    game1150_neg_keys == {},
    game1150_pos == "はい。",
    game1150_pos_keys == {"走り": ["3日間走った", "昨日3時間走らなかった"]} or game1150_pos_keys == {"走り": ["3日間走った"]},
    game1150_hneg == "はい。",
    "昨日3時間走らなかった" in game1150_hneg_keys.get("走り", []),
))
print("game1150_negative_longduration_guard_ok:", game1150_ok)

#1149 日間/週間 duration unit+bare N日 fake object guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1149_dayweek_duration_ok": game1149_ok,'''
new3='''    "game1150_negative_longduration_guard_ok": game1150_ok,
    "game1149_dayweek_duration_ok": game1149_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1150 inserted')
