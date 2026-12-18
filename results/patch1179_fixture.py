from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1178 non-aspectual compound guard。'''
new='''#1179 disjunctive suru guard。`泳ぐか走るかした`のnon-word key`泳ぐか走るか`corruption——
# どちらが発生したか不明なのにevent化はtruthfulness violation。参加した等の単一か suru名詞は構造除外。
import copy as _copy1179
game1179_saved_index = _copy1179.deepcopy(dict(srv.experience_index))
game1179_saved_knowledge = _copy1179.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1179_a_resp = post("昨日泳ぐか走るかした")
game1179_a_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日会議に参加した")
game1179_b_echo = post("参加の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日確認した")
game1179_c_echo = post("確認の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1179_saved_index)
srv.knowledge_index.update(game1179_saved_knowledge)
game1179_ok = all((
    game1179_a_resp.startswith("すみません") and game1179_a_keys == [],
    game1179_b_echo == "昨日会議に参加した。",
    game1179_c_echo == "昨日確認した。",
))
print("game1179_disjunctive_suru_guard_ok:", game1179_ok)

#1178 non-aspectual compound guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1178_nonaspectual_compound_guard_ok": game1178_ok,'''
new3='''    "game1179_disjunctive_suru_guard_ok": game1179_ok,
    "game1178_nonaspectual_compound_guard_ok": game1178_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1179 inserted')
