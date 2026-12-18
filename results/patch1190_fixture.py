from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1189 recipient-attributive stranding。'''
new='''#1190 counter 匹 registration。`2匹の猫`/`1匹猫`のfusion junk key corruption——
# 匹がcounter list未登録でattributive/quantity machineryに乗らなかった。2冊/2個無退行必須。
import copy as _copy1190
game1190_saved_index = _copy1190.deepcopy(dict(srv.experience_index))
game1190_saved_knowledge = _copy1190.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日2匹の猫を見た")
game1190_a_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1190_a_echo = post("猫の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日1匹猫を見た")
game1190_b_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日2冊の本を読んだ")
game1190_c_echo = post("本の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日2個のパンを食べた")
game1190_d_echo = post("パンの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1190_saved_index)
srv.knowledge_index.update(game1190_saved_knowledge)
game1190_ok = all((
    game1190_a_keys == ["猫"] and game1190_a_echo == "昨日2匹の猫を見た。",
    game1190_b_keys == ["猫"],
    game1190_c_echo == "昨日本を2冊読んだ。",
    game1190_d_echo == "昨日パンを2個食べた。",
))
print("game1190_hiki_counter_ok:", game1190_ok)

#1189 recipient-attributive stranding。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1189_recipient_stranding_ok": game1189_ok,'''
new3='''    "game1190_hiki_counter_ok": game1190_ok,
    "game1189_recipient_stranding_ok": game1189_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1190 inserted')
