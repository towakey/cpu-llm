from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1197 counterfactual regret guard。'''
new='''#1198 focus particle fusion。`昨日こそ泳いだ`のnonsense surface`こそを泳いだ`+
# `昨日こそ映画を見た`のjunk key`こそ映画`——write-ack lying cluster。
import copy as _copy1198
game1198_saved_index = _copy1198.deepcopy(dict(srv.experience_index))
game1198_saved_knowledge = _copy1198.deepcopy(dict(srv.knowledge_index))
game1198_results = []
for game1198_w in (
    "昨日こそ映画を見た",
    "昨日だけ映画を見た",
    "再び映画を見た",
    "昨日こそ泳いだ",
    "昨日だけ泳いだ",
    "パンだけ食べた",
    "パンこそ食べた",
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    game1198_results.append((game1198_w, post(game1198_w), {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}))
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1198_saved_index)
srv.knowledge_index.update(game1198_saved_knowledge)
game1198_ok = all((
    game1198_results[0][2] == {"映画": ["昨日映画を見た"]},
    game1198_results[1][2] == {"映画": ["昨日映画を見た"]},
    game1198_results[2][2] == {"映画": ["映画を見た"]},
    game1198_results[3][2] == {},
    game1198_results[4][2] == {},
    game1198_results[5][2] == {"パン": ["パンを食べた"]},
    game1198_results[6][2] == {"パン": ["パンを食べた"]},
))
print("game1198_focus_particle_ok:", game1198_ok)

#1197 counterfactual regret guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1197_counterfactual_regret_ok": game1197_ok,'''
new3='''    "game1198_focus_particle_ok": game1198_ok,
    "game1197_counterfactual_regret_ok": game1197_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1198 inserted')
