from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1107 tari chain object correction boundary。'''
new='''#1108 quantity-led chained object strip。`見て3時間本を読んだ`でquantityがclause action adjunct
# にもかかわらずobject candidateに融合しfake topic key`3時間本`生成+真object無索引のwrite-ack
# corruption。nounはquantityで始まらないためstripはunambiguous。映画/本/母/手紙は確立済み。
import copy as _copy1108
game1108_saved_index = _copy1108.deepcopy(dict(srv.experience_index))
game1108_saved_knowledge = _copy1108.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て3時間本を読んだ")
game1108_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1108_book = post("本の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1108_saved_index)
srv.knowledge_index.update(game1108_saved_knowledge)
game1108_ok = all((
    game1108_keys == ["映画", "本"],
    game1108_book == "昨日映画を見て3時間本を読んだ。",
))
print("game1108_quantity_chained_object_ok:", game1108_ok)

#1107 tari chain object correction boundary。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1107_tari_correction_boundary_ok": game1107_ok,'''
new3='''    "game1108_quantity_chained_object_ok": game1108_ok,
    "game1107_tari_correction_boundary_ok": game1107_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1108 inserted')
