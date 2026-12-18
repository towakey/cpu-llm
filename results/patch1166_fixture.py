from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1165 bare godan nakya stem topic化。'''
new='''#1166 desire place/quantity fusion strip。`計測館で泳ぎたい`の`計測館で`/`3時間泳ぎたい`の
# `3時間`fake key write-ack lying——companion/adjective stripと同class。泳ぎ/寝/本/計測館/家/駅は確立済み。
import copy as _copy1166
game1166_saved_index = _copy1166.deepcopy(dict(srv.experience_index))
game1166_saved_knowledge = _copy1166.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("明日計測館で泳ぎたい")
game1166_a_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("明日3時間泳ぎたい")
game1166_b_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("明日家で寝たい")
game1166_c_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("明日計測館に行きたい")
game1166_d_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1166_saved_index)
srv.knowledge_index.update(game1166_saved_knowledge)
game1166_ok = all((
    game1166_a_keys == {"泳ぎ": ["明日計測館で泳ぎたい"], "計測館": ["明日計測館で泳ぎたい"]},
    game1166_b_keys == {"泳ぎ": ["明日3時間泳ぎたい"]},
    game1166_c_keys == {"寝": ["明日家で寝たい"], "家": ["明日家で寝たい"]},
    game1166_d_keys == {"計測館": ["明日計測館に行きたい"]},
))
print("game1166_desire_place_quantity_strip_ok:", game1166_ok)

#1165 bare godan nakya stem topic化。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1165_nakya_stem_topic_ok": game1165_ok,'''
new3='''    "game1166_desire_place_quantity_strip_ok": game1166_ok,
    "game1165_nakya_stem_topic_ok": game1165_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1166 inserted')
