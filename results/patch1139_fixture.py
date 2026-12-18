from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1138 chain count訂正routing。'''
new='''#1139 count+adjunct/time同時訂正。`昨日3回走った`+`いや、5回母と走った`でplain count armの
# adjunct/time equality要求により訂正が独立write化——撤回対象がstale countで生存しcount queryが
# 矛盾echo。訂正入力は完全なreplacement statement——retract+write経路(delete+write)でcanonical
# adjunct位置/count metadata/time継承が無償compose。走り/映画/母/泳ぎは確立済み。
import copy as _copy1139
game1139_saved_index = _copy1139.deepcopy(dict(srv.experience_index))
game1139_saved_knowledge = _copy1139.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日3回走った")
game1139_adjunct = post("いや、5回母と走った")
game1139_adjunct_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1139_adjunct_counts = dict(srv.experience_index.get("__counts__", {}))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日3回映画を見た")
game1139_obj = post("いや、5回母と映画を見た")
game1139_obj_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日3回走った")
game1139_time = post("いや、おととい5回走った")
game1139_time_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1139_saved_index)
srv.knowledge_index.update(game1139_saved_knowledge)
game1139_ok = all((
    game1139_adjunct == "はい。",
    game1139_adjunct_keys == {"走り": ["昨日母と5回走った"], "母": ["昨日母と5回走った"]},
    game1139_adjunct_counts == {"昨日母と5回走った": 5},
    game1139_obj == "はい。",
    game1139_obj_keys == {"映画": ["昨日映画を母と5回見た"], "母": ["昨日映画を母と5回見た"]},
    game1139_time == "はい。",
    game1139_time_keys == {"走り": ["2日前5回走った"]},
))
print("game1139_count_adjunct_time_correction_ok:", game1139_ok)

#1138 chain count訂正routing。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1138_chain_count_correction_routing_ok": game1138_ok,'''
new3='''    "game1139_count_adjunct_time_correction_ok": game1139_ok,
    "game1138_chain_count_correction_routing_ok": game1138_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1139 inserted')
