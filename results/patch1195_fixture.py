from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1194 purpose subordinate inversion。'''
new='''#1195 opener fusion strip。`やっぱり映画を見た`のjunk key`やっぱり映画`+`確かに`の
# reorder mangling`かに映画を確見た`——write-ack lying class。2層stripでclosure。
import copy as _copy1195
game1195_saved_index = _copy1195.deepcopy(dict(srv.experience_index))
game1195_saved_knowledge = _copy1195.deepcopy(dict(srv.knowledge_index))
game1195_results = []
for game1195_w in (
    "やっぱり映画を見た",
    "昨日やっぱり映画を見た",
    "もちろん映画を見た",
    "確かに映画を見た",
    "昨日映画を見た",
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1195_w)
    game1195_results.append((sorted(k for k in srv.experience_index if not k.startswith("__")), list(srv.experience_index.get("映画", []))))
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1195_saved_index)
srv.knowledge_index.update(game1195_saved_knowledge)
game1195_ok = all((
    game1195_results[0] == (["映画"], ["映画を見た"]),
    game1195_results[1] == (["映画"], ["昨日映画を見た"]),
    game1195_results[2] == (["映画"], ["映画を見た"]),
    game1195_results[3] == (["映画"], ["映画を見た"]),
    game1195_results[4] == (["映画"], ["昨日映画を見た"]),
))
print("game1195_opener_fusion_ok:", game1195_ok)

#1194 purpose subordinate inversion。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1194_purpose_subordinate_ok": game1194_ok,'''
new3='''    "game1195_opener_fusion_ok": game1195_ok,
    "game1194_purpose_subordinate_ok": game1194_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1195 inserted')
