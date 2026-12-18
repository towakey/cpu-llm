from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1195 opener fusion strip。'''
new='''#1196 opener batch extension。scan 173の残件(さすがに/まず/とにかく/なんとか/案外/意外と/さすが/結局のところ)——
# #1195と同class、batch closure。
import copy as _copy1196
game1196_saved_index = _copy1196.deepcopy(dict(srv.experience_index))
game1196_saved_knowledge = _copy1196.deepcopy(dict(srv.knowledge_index))
game1196_results = []
for game1196_w in (
    "さすがに映画を見た",
    "まず映画を見た",
    "とにかく映画を見た",
    "なんとか映画を見た",
    "案外映画を見た",
    "意外と映画を見た",
    "まずは映画を見た",
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1196_w)
    game1196_results.append((sorted(k for k in srv.experience_index if not k.startswith("__")), list(srv.experience_index.get("映画", []))))
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1196_saved_index)
srv.knowledge_index.update(game1196_saved_knowledge)
game1196_ok = all((
    game1196_results[0] == (["映画"], ["映画を見た"]),
    game1196_results[1] == (["映画"], ["映画を見た"]),
    game1196_results[2] == (["映画"], ["映画を見た"]),
    game1196_results[3] == (["映画"], ["映画を見た"]),
    game1196_results[4] == (["映画"], ["映画を見た"]),
    game1196_results[5] == (["映画"], ["映画を見た"]),
    game1196_results[6] == (["映画"], ["映画を見た"]),
))
print("game1196_opener_batch_ok:", game1196_ok)

#1195 opener fusion strip。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1195_opener_fusion_ok": game1195_ok,'''
new3='''    "game1196_opener_batch_ok": game1196_ok,
    "game1195_opener_fusion_ok": game1195_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1196 inserted')
