from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1175 adverb-morphology drop-wo guard。'''
new='''#1176 counterfactual/past-plan guard。`泳ぐべきだった`/`泳ぐ予定だった`のnon-word key
# (`泳ぐべき`/`泳ぐ予定`)write-ack lying+反実仮想のtruthfuleness violation——発生しない事象のevent化reject。
import copy as _copy1176
game1176_saved_index = _copy1176.deepcopy(dict(srv.experience_index))
game1176_saved_knowledge = _copy1176.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1176_a_resp = post("昨日泳ぐべきだった")
game1176_a_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1176_b_resp = post("昨日映画を見るべきだった")
game1176_b_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1176_c_resp = post("昨日走るはずだった")
game1176_c_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日泳いだ")
game1176_d_echo = post("泳ぎの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1176_saved_index)
srv.knowledge_index.update(game1176_saved_knowledge)
game1176_ok = all((
    game1176_a_resp.startswith("すみません") and game1176_a_keys == [],
    game1176_b_resp.startswith("すみません") and game1176_b_keys == [],
    game1176_c_resp.startswith("すみません") and game1176_c_keys == [],
    game1176_d_echo == "昨日泳いだ。",
))
print("game1176_counterfactual_guard_ok:", game1176_ok)

#1175 adverb-morphology drop-wo guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1175_adverb_morphology_guard_ok": game1175_ok,'''
new3='''    "game1176_counterfactual_guard_ok": game1176_ok,
    "game1175_adverb_morphology_guard_ok": game1175_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1176 inserted')
