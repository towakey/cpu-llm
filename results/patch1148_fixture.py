from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1147 movement/suru past habitual。'''
new='''#1148 multi-write eval訂正adjacency。`昨日映画を見た！面白かった！`後の`いや、つまらなかった`が
# adjacency len==1制限でhonest全落ち——multi-writeのLAST assertionをadjacentに。映画は確立済み。
import copy as _copy1148
game1148_saved_index = _copy1148.deepcopy(dict(srv.experience_index))
game1148_saved_knowledge = _copy1148.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見た！面白かった！")
game1148_corr = post("いや、つまらなかった")
game1148_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見た")
post("映画は楽しかった")
game1148_ctrl = post("いや、つまらなかった")
game1148_ctrl_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1148_saved_index)
srv.knowledge_index.update(game1148_saved_knowledge)
game1148_ok = all((
    game1148_corr == "はい。",
    game1148_keys == {"映画": ["昨日映画を見た", "昨日映画はつまらなかった"]},
    game1148_ctrl == "はい。",
    game1148_ctrl_keys == {"映画": ["昨日映画を見た", "映画はつまらなかった"]},
))
print("game1148_multiwrite_eval_correction_ok:", game1148_ok)

#1147 movement/suru past habitual。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1147_movement_suru_habitual_ok": game1147_ok,'''
new3='''    "game1148_multiwrite_eval_correction_ok": game1148_ok,
    "game1147_movement_suru_habitual_ok": game1147_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1148 inserted')
