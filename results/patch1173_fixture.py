from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1172 quantity-led chain early parse。'''
new='''#1173 passive agent extraction。`母に褒められた`のagent無索引write-ack lying——に-marked agentは
# recipient/companionと同じtruthful involvement key。godan passive`れた`末尾(噛まれた/呼ばれた)もcover。
import copy as _copy1173
game1173_saved_index = _copy1173.deepcopy(dict(srv.experience_index))
game1173_saved_knowledge = _copy1173.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母に褒められた")
game1173_a_echo = post("母の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日犬に噛まれた")
game1173_b_echo = post("犬の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日友達に誘われた")
game1173_c_echo = post("友達の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館に行った")
game1173_d_echo = post("計測館の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1173_saved_index)
srv.knowledge_index.update(game1173_saved_knowledge)
game1173_ok = all((
    game1173_a_echo == "昨日母に褒められた。",
    game1173_b_echo == "昨日犬に噛まれた。",
    game1173_c_echo == "昨日友達に誘われた。",
    game1173_d_echo == "昨日計測館に行った。",
))
print("game1173_passive_agent_ok:", game1173_ok)

#1172 quantity-led chain early parse。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1172_quantity_led_chain_ok": game1172_ok,'''
new3='''    "game1173_passive_agent_ok": game1173_ok,
    "game1172_quantity_led_chain_ok": game1172_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1173 inserted')
