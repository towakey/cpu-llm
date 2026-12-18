from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1155 past-sequential たら split。'''
new='''#1156 connector-linked time inheritance。causal/temporal/concessive/sequential句は1文1時間枠——
# 第二句も`昨日`を継承しdated query開通。sentence-boundary splitは従来通りtimeless(ambiguous scope)。
# 疲れ/泳ぎ/映画/パン/寝/本は確立済み。
import copy as _copy1156
game1156_saved_index = _copy1156.deepcopy(dict(srv.experience_index))
game1156_saved_knowledge = _copy1156.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日疲れたのに泳いだ")
game1156_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1156_q = post("昨日泳いだ？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見た。本を読んだ")
game1156_r_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1156_saved_index)
srv.knowledge_index.update(game1156_saved_knowledge)
game1156_ok = all((
    game1156_keys == {"疲れ": ["昨日疲れた"], "泳ぎ": ["昨日泳いだ"]},
    game1156_q == "昨日泳いだ。",
    game1156_r_keys == {"映画": ["昨日映画を見た"], "本": ["本を読んだ"]},
))
print("game1156_connector_time_inheritance_ok:", game1156_ok)

#1155 past-sequential たら split。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1155_tara_sequential_split_ok": game1155_ok,'''
new3='''    "game1156_connector_time_inheritance_ok": game1156_ok,
    "game1155_tara_sequential_split_ok": game1155_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1156 inserted')
