from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1148 multi-write eval訂正adjacency。'''
new='''#1149 日間/週間 duration unit+bare N日 fake object guard。`3日間走った`/`2週間走った`が
# fake object corruption(`3日間を走った`)だったwrite-ack lyingをduration quantity化で修正、
# bare`3日走った`はduration/date ambiguityでhonest-None化。走り/映画は確立済み。
import copy as _copy1149
game1149_saved_index = _copy1149.deepcopy(dict(srv.experience_index))
game1149_saved_knowledge = _copy1149.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1149_day = post("3日間走った")
game1149_day_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1149_day_q = post("走りの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
game1149_week = post("2週間走った")
game1149_week_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
game1149_bare = post("3日走った")
game1149_bare_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1149_saved_index)
srv.knowledge_index.update(game1149_saved_knowledge)
game1149_ok = all((
    game1149_day == "はい。",
    game1149_day_keys == {"走り": ["3日間走った"]},
    game1149_day_q == "3日間走った。",
    game1149_week == "はい。",
    game1149_week_keys == {"走り": ["2週間走った"]},
    game1149_bare != "はい。",
    game1149_bare_keys == {},
))
print("game1149_dayweek_duration_ok:", game1149_ok)

#1148 multi-write eval訂正adjacency。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1148_multiwrite_eval_correction_ok": game1148_ok,'''
new3='''    "game1149_dayweek_duration_ok": game1149_ok,
    "game1148_multiwrite_eval_correction_ok": game1148_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1149 inserted')
