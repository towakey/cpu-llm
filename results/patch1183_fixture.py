from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1182 nasal-stem copula steal。'''
new='''#1183 desire/conditional fragment guard。`母は読みたい`/`母は読めば`のgarbage fact corruption——
# desire/conditional auxiliary fragmentのsystematic残件。かわいい/優しい/先生の正当fact無退行必須。
import copy as _copy1183
game1183_saved_index = _copy1183.deepcopy(dict(srv.experience_index))
game1183_saved_knowledge = _copy1183.deepcopy(dict(srv.knowledge_index))
for game1183_input in ("母は読みたい", "母は泳ぎたい", "母は読めば", "母は走れば"):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    game1183_facts = dict(srv.knowledge_index)
    post(game1183_input)
    game1183_facts = dict(srv.knowledge_index)
    if game1183_facts:
        game1183_bad = game1183_input
        break
else:
    game1183_bad = None
srv.experience_index.clear()
srv.knowledge_index.clear()
post("母はかわいい")
game1183_b_fact = srv.knowledge_index.get("母")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("母は優しい")
game1183_c_fact = srv.knowledge_index.get("母")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("母は先生")
game1183_d_fact = srv.knowledge_index.get("母")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1183_saved_index)
srv.knowledge_index.update(game1183_saved_knowledge)
game1183_ok = all((
    game1183_bad is None,
    game1183_b_fact == ["かわいい"],
    game1183_c_fact == ["優しい"],
    game1183_d_fact == ["先生"],
))
print("game1183_desire_conditional_fragment_ok:", game1183_ok)

#1182 nasal-stem copula steal。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1182_nasal_copula_steal_ok": game1182_ok,'''
new3='''    "game1183_desire_conditional_fragment_ok": game1183_ok,
    "game1182_nasal_copula_steal_ok": game1182_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1183 inserted')
