from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1150 negative長期duration fake object guard。'''
new='''#1151 bare eval adjective adjacent帰属。bare`つまらなかった`がnegative frame経由で自己key
# fake event化(write-ack lying)、positiveはhonest-Noneだった非対称を、write-adjacent topicへの
# eval帰属で両極開通。疲れたはintransitive所有でexclude。映画/疲れは確立済み。
import copy as _copy1151
game1151_saved_index = _copy1151.deepcopy(dict(srv.experience_index))
game1151_saved_knowledge = _copy1151.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見た")
game1151_neg = post("つまらなかった")
game1151_neg_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見た")
game1151_pos = post("面白かった")
game1151_pos_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
game1151_bare = post("つまらなかった")
game1151_bare_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日疲れた")
game1151_tsukare_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1151_saved_index)
srv.knowledge_index.update(game1151_saved_knowledge)
game1151_ok = all((
    game1151_neg == "はい。",
    game1151_neg_keys == {"映画": ["昨日映画を見た", "映画はつまらなかった"]},
    game1151_pos == "はい。",
    game1151_pos_keys == {"映画": ["昨日映画を見た", "映画は面白かった"]},
    game1151_bare != "はい。",
    game1151_bare_keys == {},
    game1151_tsukare_keys == {"疲れ": ["昨日疲れた"]},
))
print("game1151_bare_eval_attachment_ok:", game1151_ok)

#1150 negative長期duration fake object guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1150_negative_longduration_guard_ok": game1150_ok,'''
new3='''    "game1151_bare_eval_attachment_ok": game1151_ok,
    "game1150_negative_longduration_guard_ok": game1150_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1151 inserted')
