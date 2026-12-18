from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1159 wo-drop chain rewrite companion guard。'''
new='''#1160 intransitive adjunct substitution訂正。`昨日母と泳いだ`→`いや、父と泳いだ`の
# correction-ack without effect(object-shaped armは全てを必須でintransitive target不通)。
# 泳ぎ/母/父/計測館は確立済み。
import copy as _copy1160
game1160_saved_index = _copy1160.deepcopy(dict(srv.experience_index))
game1160_saved_knowledge = _copy1160.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母と泳いだ")
post("いや、父と泳いだ")
game1160_a_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1160_a_mother = post("母の経験は？")
game1160_a_father = post("父の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日家で泳いだ")
post("いや、計測館で泳いだ")
game1160_b_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1160_saved_index)
srv.knowledge_index.update(game1160_saved_knowledge)
game1160_ok = all((
    game1160_a_keys == {"泳ぎ": ["昨日父と泳いだ"], "父": ["昨日父と泳いだ"]},
    game1160_a_mother == "母の経験はまだ覚えていません。",
    game1160_a_father == "昨日父と泳いだ。",
    game1160_b_keys == {"泳ぎ": ["昨日計測館で泳いだ"], "計測館": ["昨日計測館で泳いだ"]},
))
print("game1160_intransitive_adjunct_substitution_ok:", game1160_ok)

#1159 wo-drop chain rewrite companion guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1159_wodrop_chain_companion_guard_ok": game1159_ok,'''
new3='''    "game1160_intransitive_adjunct_substitution_ok": game1160_ok,
    "game1159_wodrop_chain_companion_guard_ok": game1159_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1160 inserted')
