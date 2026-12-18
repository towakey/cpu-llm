from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1191 counter batch registration。'''
new='''#1192 counter list unification。`3匹の猫`がcanonical reorderせずcorrection machinery不達だった
# corruption 3形(attributive target生存+count drop write/count drop replacement/double-count nonsense)——
# counter list inconsistencyが根因。canonical統一で全compose。
import copy as _copy1192
game1192_saved_index = _copy1192.deepcopy(dict(srv.experience_index))
game1192_saved_knowledge = _copy1192.deepcopy(dict(srv.knowledge_index))
game1192_results = []
for game1192_w, game1192_c in (
    ("昨日2匹の猫を見た", "いや、3匹の猫を見た"),
    ("昨日猫を2匹見た", "いや、3匹の猫を見た"),
    ("昨日2匹の猫を見た", "いや、3匹見た"),
    ("昨日2冊の本を読んだ", "いや、3冊の本を読んだ"),
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1192_w)
    post(game1192_c)
    if "本" in game1192_w:
        game1192_results.append(list(srv.experience_index.get("本", [])))
    else:
        game1192_results.append(list(srv.experience_index.get("猫", [])))
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1192_saved_index)
srv.knowledge_index.update(game1192_saved_knowledge)
game1192_ok = all((
    game1192_results[0] == ["昨日猫を3匹見た"],
    game1192_results[1] == ["昨日猫を3匹見た"],
    game1192_results[2] == ["昨日猫を3匹見た"],
    game1192_results[3] == ["昨日本を3冊読んだ"],
))
print("game1192_counter_unification_ok:", game1192_ok)

#1191 counter batch registration。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1191_counter_batch_ok": game1191_ok,'''
new3='''    "game1192_counter_unification_ok": game1192_ok,
    "game1191_counter_batch_ok": game1191_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1192 inserted')
