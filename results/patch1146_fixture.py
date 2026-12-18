from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1145 habitual adjunct indexing。'''
new='''#1146 habitual chain第一clause索引。`毎日泳いで寝た`はfreq-ledでchain write frames外れ——
# write primaryがfinal verb`寝`になり、extractionはfirst-only設計(戻り値final topic)で
# 泳ぎが無索引——`泳ぎの経験は？`denialのwrite-ack lying。extractionを両topic返しに。
# 泳ぎ/寝/歩きは確立済み。
import copy as _copy1146
game1146_saved_index = _copy1146.deepcopy(dict(srv.experience_index))
game1146_saved_knowledge = _copy1146.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1146_write = post("毎日泳いで寝た")
game1146_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1146_recall = post("泳ぎの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日泳いで寝た")
game1146_epi_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1146_saved_index)
srv.knowledge_index.update(game1146_saved_knowledge)
game1146_ok = all((
    game1146_write == "はい。",
    game1146_keys == {"寝": ["毎日泳いで寝た"], "泳ぎ": ["毎日泳いで寝た"]},
    game1146_recall == "毎日泳いで寝た。",
    game1146_epi_keys == {"泳ぎ": ["昨日泳いで寝た"], "寝": ["昨日泳いで寝た"]},
))
print("game1146_habitual_chain_indexing_ok:", game1146_ok)

#1145 habitual adjunct indexing。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1145_habitual_adjunct_indexing_ok": game1145_ok,'''
new3='''    "game1146_habitual_chain_indexing_ok": game1146_ok,
    "game1145_habitual_adjunct_indexing_ok": game1145_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1146 inserted')
