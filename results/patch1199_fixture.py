from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1198 focus particle fusion。'''
new='''#1199 manner/degree adverb steal。`昨日超泳いだ`のnonsense surface`超を泳いだ`class——
# lead adverb extensionでcoverage化(honest-Noneでなく正しいparseへ)。
import copy as _copy1199
game1199_saved_index = _copy1199.deepcopy(dict(srv.experience_index))
game1199_saved_knowledge = _copy1199.deepcopy(dict(srv.knowledge_index))
game1199_results = []
for game1199_w in (
    "昨日超泳いだ",
    "昨日ガチ泳いだ",
    "昨日死ぬほど泳いだ",
    "昨日一生懸命泳いだ",
    "昨日精一杯泳いだ",
    "昨日ガンガン泳いだ",
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1199_w)
    game1199_results.append({k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")})
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1199_saved_index)
srv.knowledge_index.update(game1199_saved_knowledge)
game1199_ok = all((
    game1199_results[0] == {"泳ぎ": ["昨日泳いだ"]},
    game1199_results[1] == {"泳ぎ": ["昨日泳いだ"]},
    game1199_results[2] == {"泳ぎ": ["昨日泳いだ"]},
    game1199_results[3] == {"泳ぎ": ["昨日泳いだ"]},
    game1199_results[4] == {"泳ぎ": ["昨日泳いだ"]},
    game1199_results[5] == {"泳ぎ": ["昨日泳いだ"]},
))
print("game1199_manner_adverb_ok:", game1199_ok)

#1198 focus particle fusion。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1198_focus_particle_ok": game1198_ok,'''
new3='''    "game1199_manner_adverb_ok": game1199_ok,
    "game1198_focus_particle_ok": game1198_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1199 inserted')
