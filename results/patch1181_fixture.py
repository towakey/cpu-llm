from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1180 chained payment te-form guard。'''
new='''#1181 hearsay quotative subject guard。`母は映画を見たって`のhearsay flatten corruption——
# 報告を直接assertion化するtruthfulness violation。first-person emphatic`映画を見たって`は無退行必須。
import copy as _copy1181
game1181_saved_index = _copy1181.deepcopy(dict(srv.experience_index))
game1181_saved_knowledge = _copy1181.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1181_a_resp = post("母は映画を見たって")
game1181_a_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1181_b_resp = post("母は泳いだって")
game1181_b_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見たって")
game1181_c_echo = post("映画の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日泳いだって")
game1181_d_echo = post("泳ぎの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1181_saved_index)
srv.knowledge_index.update(game1181_saved_knowledge)
game1181_ok = all((
    game1181_a_resp.startswith("すみません") and game1181_a_keys == [],
    game1181_b_resp.startswith("すみません") and game1181_b_keys == [],
    game1181_c_echo == "昨日映画を見た。",
    game1181_d_echo == "昨日泳いだ。",
))
print("game1181_hearsay_quotative_guard_ok:", game1181_ok)

#1180 chained payment te-form guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1180_chained_payment_guard_ok": game1180_ok,'''
new3='''    "game1181_hearsay_quotative_guard_ok": game1181_ok,
    "game1180_chained_payment_guard_ok": game1180_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1181 inserted')
