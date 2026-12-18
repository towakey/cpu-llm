from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1181 hearsay quotative subject guard。'''
new='''#1182 nasal-stem copula steal。`母は読んだ/飲んだ/死んだ/遊んだ(って)`のgarbage fact`母=読ん`corruption——
# む/ぶ/ぬ動詞過去のsystematic class。パン/先生の正当fact無退行必須。
import copy as _copy1182
game1182_saved_index = _copy1182.deepcopy(dict(srv.experience_index))
game1182_saved_knowledge = _copy1182.deepcopy(dict(srv.knowledge_index))
for game1182_input in ("母は読んだって", "母は飲んだって", "母は死んだって", "母は遊んだって"):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    game1182_resp = post(game1182_input)
    game1182_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
    game1182_facts = dict(srv.knowledge_index)
    if not (game1182_resp.startswith("すみません") and game1182_keys == [] and game1182_facts == {}):
        game1182_bad = game1182_input
        break
else:
    game1182_bad = None
srv.experience_index.clear()
srv.knowledge_index.clear()
post("母はパン")
game1182_b_fact = srv.knowledge_index.get("母")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("母は先生")
game1182_c_fact = srv.knowledge_index.get("母")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1182_saved_index)
srv.knowledge_index.update(game1182_saved_knowledge)
game1182_ok = all((
    game1182_bad is None,
    game1182_b_fact == ["パン"],
    game1182_c_fact == ["先生"],
))
print("game1182_nasal_copula_steal_ok:", game1182_ok)

#1181 hearsay quotative subject guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1181_hearsay_quotative_guard_ok": game1181_ok,'''
new3='''    "game1182_nasal_copula_steal_ok": game1182_ok,
    "game1181_hearsay_quotative_guard_ok": game1181_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1182 inserted')
