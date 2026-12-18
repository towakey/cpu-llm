from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1160 intransitive adjunct substitution訂正。'''
new='''#1161 intransitive time+adjunct同時訂正。`いや、おととい父と泳いだ`のcorrection-ack
# without effect+date metadata stale——time prefixがfragment charsetと衝突(`おととい`のと)。
# event_rewrite armのdate rebuildはreplace後順序必須。泳ぎ/母/父は確立済み。
import copy as _copy1161
game1161_saved_index = _copy1161.deepcopy(dict(srv.experience_index))
game1161_saved_knowledge = _copy1161.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母と泳いだ")
post("いや、おととい父と泳いだ")
game1161_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1161_mother = post("母の経験は？")
game1161_father = post("父の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母と泳いだ")
post("いや、父と泳いだ")
game1161_timeless_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1161_saved_index)
srv.knowledge_index.update(game1161_saved_knowledge)
game1161_ok = all((
    game1161_keys == {"泳ぎ": ["おととい父と泳いだ"], "父": ["おととい父と泳いだ"]},
    game1161_mother == "母の経験はまだ覚えていません。",
    game1161_father == "おととい父と泳いだ。",
    game1161_timeless_keys == {"泳ぎ": ["昨日父と泳いだ"], "父": ["昨日父と泳いだ"]},
))
print("game1161_intransitive_time_adjunct_correction_ok:", game1161_ok)

#1160 intransitive adjunct substitution訂正。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1160_intransitive_adjunct_substitution_ok": game1160_ok,'''
new3='''    "game1161_intransitive_time_adjunct_correction_ok": game1161_ok,
    "game1160_intransitive_adjunct_substitution_ok": game1160_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1161 inserted')
