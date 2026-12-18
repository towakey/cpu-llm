from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1176 counterfactual/past-plan guard。'''
new='''#1177 unrealized/clause-nominalized guard。`泳ぎそうになった`/`泳ぐところだった`の未発生事象event化+
# non-word key、`泳ぐところを見た`の`泳ぐところ`/`泳ぐ`/`ころ`三重non-word key corruptionをhonest-None化。
import copy as _copy1177
game1177_saved_index = _copy1177.deepcopy(dict(srv.experience_index))
game1177_saved_knowledge = _copy1177.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1177_a_resp = post("昨日泳ぎそうになった")
game1177_a_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1177_b_resp = post("昨日泳ぐところだった")
game1177_b_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1177_c_resp = post("昨日泳ぐところを見た")
game1177_c_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日泳いだ")
game1177_d_echo = post("泳ぎの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1177_saved_index)
srv.knowledge_index.update(game1177_saved_knowledge)
game1177_ok = all((
    game1177_a_resp.startswith("すみません") and game1177_a_keys == [],
    game1177_b_resp.startswith("すみません") and game1177_b_keys == [],
    game1177_c_resp.startswith("すみません") and game1177_c_keys == [],
    game1177_d_echo == "昨日泳いだ。",
))
print("game1177_unrealized_clause_guard_ok:", game1177_ok)

#1176 counterfactual/past-plan guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1176_counterfactual_guard_ok": game1176_ok,'''
new3='''    "game1177_unrealized_clause_guard_ok": game1177_ok,
    "game1176_counterfactual_guard_ok": game1176_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1177 inserted')
