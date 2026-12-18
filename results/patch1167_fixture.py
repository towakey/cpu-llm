from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1166 desire place/quantity fusion strip。'''
new='''#1167 nakya place/quantity fusion strip。desire(#1166)と同class——`計測館で泳がなきゃ`の
# `計測館で`/`3時間`/`駅で本`fake key write-ack lying。strip順序で`家で寝なきゃ`coverage gain。
# 泳ぎ/寝/本/計測館/家/駅/牛乳は確立済み。
import copy as _copy1167
game1167_saved_index = _copy1167.deepcopy(dict(srv.experience_index))
game1167_saved_knowledge = _copy1167.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("明日計測館で泳がなきゃ")
game1167_a_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("明日3時間泳がなきゃ")
game1167_b_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("明日家で寝なきゃ")
game1167_c_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("明日駅で本を買わなきゃ")
game1167_d_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("明日計測館に行かなきゃ")
game1167_e_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1167_saved_index)
srv.knowledge_index.update(game1167_saved_knowledge)
game1167_ok = all((
    game1167_a_keys == {"泳ぎ": ["明日計測館で泳がなきゃ"], "計測館": ["明日計測館で泳がなきゃ"]},
    game1167_b_keys == {"泳ぎ": ["明日3時間泳がなきゃ"]},
    game1167_c_keys == {"寝": ["明日家で寝なきゃ"], "家": ["明日家で寝なきゃ"]},
    game1167_d_keys == {"本": ["明日駅で本を買わなきゃ"]},
    game1167_e_keys == {"計測館": ["明日計測館に行かなきゃ"]},
))
print("game1167_nakya_place_quantity_strip_ok:", game1167_ok)

#1166 desire place/quantity fusion strip。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1166_desire_place_quantity_strip_ok": game1166_ok,'''
new3='''    "game1167_nakya_place_quantity_strip_ok": game1167_ok,
    "game1166_desire_place_quantity_strip_ok": game1166_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1167 inserted')
