from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1177 unrealized/clause-nominalized guard。'''
new='''#1178 non-aspectual compound guard。`泳ぎ忘れた`(forgetting=未発生)のtruthfuleness violationと
# `泳ぎ直した`/`走り抜いた`/`泳ぎ切った`のを挿入意味変更rewrite(`を直した`=fixed等)をhonest-None化。
# aspectual始めた/終わったとobject writeは無退行維持。
import copy as _copy1178
game1178_saved_index = _copy1178.deepcopy(dict(srv.experience_index))
game1178_saved_knowledge = _copy1178.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1178_a_resp = post("昨日泳ぎ忘れた")
game1178_a_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1178_b_resp = post("昨日走り抜いた")
game1178_b_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1178_c_resp = post("昨日泳ぎ直した")
game1178_c_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日泳ぎ始めた")
game1178_d_echo = post("泳ぎの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日パンを切った")
game1178_e_echo = post("パンの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1178_saved_index)
srv.knowledge_index.update(game1178_saved_knowledge)
game1178_ok = all((
    game1178_a_resp.startswith("すみません") and game1178_a_keys == [],
    game1178_b_resp.startswith("すみません") and game1178_b_keys == [],
    game1178_c_resp.startswith("すみません") and game1178_c_keys == [],
    game1178_d_echo == "昨日泳ぎを始めた。",
    game1178_e_echo == "昨日パンを切った。",
))
print("game1178_nonaspectual_compound_guard_ok:", game1178_ok)

#1177 unrealized/clause-nominalized guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1177_unrealized_clause_guard_ok": game1177_ok,'''
new3='''    "game1178_nonaspectual_compound_guard_ok": game1178_ok,
    "game1177_unrealized_clause_guard_ok": game1177_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1178 inserted')
