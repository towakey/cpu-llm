from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1183 desire/conditional fragment guard。'''
new='''#1184 modal/imperative auxiliary fragment guard。`母は読んでほしい`/`母は読んでください`/`母は読むべき`/
# `母は読むつもり`のgarbage fact corruption。正当fact無退行必須。
import copy as _copy1184
game1184_saved_index = _copy1184.deepcopy(dict(srv.experience_index))
game1184_saved_knowledge = _copy1184.deepcopy(dict(srv.knowledge_index))
for game1184_input in ("母は読んでほしい", "母は読んでください", "母は読むべき", "母は読むつもり", "母は泳ぐべき"):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1184_input)
    game1184_facts = dict(srv.knowledge_index)
    if game1184_facts:
        game1184_bad = game1184_input
        break
else:
    game1184_bad = None
srv.experience_index.clear()
srv.knowledge_index.clear()
post("母はかわいい")
game1184_b_fact = srv.knowledge_index.get("母")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("母は先生")
game1184_c_fact = srv.knowledge_index.get("母")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1184_saved_index)
srv.knowledge_index.update(game1184_saved_knowledge)
game1184_ok = all((
    game1184_bad is None,
    game1184_b_fact == ["かわいい"],
    game1184_c_fact == ["先生"],
))
print("game1184_modal_imperative_fragment_ok:", game1184_ok)

#1183 desire/conditional fragment guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1183_desire_conditional_fragment_ok": game1183_ok,'''
new3='''    "game1184_modal_imperative_fragment_ok": game1184_ok,
    "game1183_desire_conditional_fragment_ok": game1183_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1184 inserted')
