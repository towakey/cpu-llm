from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1156 connector-linked time inheritance。'''
new='''#1157 plain-negative aspect adverb strip。`あまり泳がなかった`/`全然泳がなかった`の
# `あまり泳`/`全然泳` fake topic write-ack lying——te-negative stripがpast negativeに届かなかった。
# 泳ぎ/映画は確立済み。
import copy as _copy1157
game1157_saved_index = _copy1157.deepcopy(dict(srv.experience_index))
game1157_saved_knowledge = _copy1157.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日あまり泳がなかった")
game1157_a_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1157_a_q = post("昨日泳がなかった？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を全然見なかった")
game1157_b_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1157_saved_index)
srv.knowledge_index.update(game1157_saved_knowledge)
game1157_ok = all((
    game1157_a_keys == {"泳ぎ": ["昨日泳がなかった"]},
    game1157_a_q == "昨日泳がなかった。",
    game1157_b_keys == {"映画": ["昨日映画を見なかった"]},
))
print("game1157_negative_aspect_adverb_strip_ok:", game1157_ok)

#1156 connector-linked time inheritance。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1156_connector_time_inheritance_ok": game1156_ok,'''
new3='''    "game1157_negative_aspect_adverb_strip_ok": game1157_ok,
    "game1156_connector_time_inheritance_ok": game1156_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1157 inserted')
