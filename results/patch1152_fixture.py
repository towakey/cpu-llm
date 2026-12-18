from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1151 bare eval adjective adjacent帰属。'''
new='''#1152 past-causal clause split。`疲れたから寝た`がcausal句dropのwrite-ack lying、
# `本を読んだから寝た`がjunk key `読んだ` corruption——multi-write splitで両句正索引。
# 第二句のtime inheritanceはconnective設計で無し(timeless truthful)。本/泳ぎ/疲れ/寝/計測館は確立済み。
import copy as _copy1152
game1152_saved_index = _copy1152.deepcopy(dict(srv.experience_index))
game1152_saved_knowledge = _copy1152.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日疲れたから寝た")
game1152_a_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日本を読んだから寝た")
game1152_b_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日泳いだので疲れた")
game1152_c_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館から歩いた")
game1152_r_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1152_saved_index)
srv.knowledge_index.update(game1152_saved_knowledge)
game1152_ok = all((
    game1152_a_keys == {"疲れ": ["昨日疲れた"], "寝": ["寝た"]},
    game1152_b_keys == {"本": ["昨日本を読んだ"], "寝": ["寝た"]},
    game1152_c_keys == {"泳ぎ": ["昨日泳いだ"], "疲れ": ["疲れた"]},
    game1152_r_keys == {"歩き": ["昨日計測館から歩いた"], "計測館": ["昨日計測館から歩いた"]},
))
print("game1152_causal_clause_split_ok:", game1152_ok)

#1151 bare eval adjective adjacent帰属。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1151_bare_eval_attachment_ok": game1151_ok,'''
new3='''    "game1152_causal_clause_split_ok": game1152_ok,
    "game1151_bare_eval_attachment_ok": game1151_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1152 inserted')
