from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1196 opener batch extension。'''
new='''#1197 counterfactual regret guard。`映画を見ればよかった`のnon-occurrence event化——
# truthfulness violation、#1176同class残件。
import copy as _copy1197
game1197_saved_index = _copy1197.deepcopy(dict(srv.experience_index))
game1197_saved_knowledge = _copy1197.deepcopy(dict(srv.knowledge_index))
game1197_results = []
for game1197_w in (
    "昨日映画を見ればよかった",
    "昨日泳げばよかった",
    "昨日パンを食べればよかった",
    "昨日映画を見た",
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    game1197_results.append((game1197_w, post(game1197_w), sorted(k for k in srv.experience_index if not k.startswith("__"))))
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1197_saved_index)
srv.knowledge_index.update(game1197_saved_knowledge)
game1197_ok = all((
    game1197_results[0][1].startswith("すみません") and game1197_results[0][2] == [],
    game1197_results[1][1].startswith("すみません") and game1197_results[1][2] == [],
    game1197_results[2][1].startswith("すみません") and game1197_results[2][2] == [],
    game1197_results[3][1] == "はい。" and game1197_results[3][2] == ["映画"],
))
print("game1197_counterfactual_regret_ok:", game1197_ok)

#1196 opener batch extension。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1196_opener_batch_ok": game1196_ok,'''
new3='''    "game1197_counterfactual_regret_ok": game1197_ok,
    "game1196_opener_batch_ok": game1196_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1197 inserted')
