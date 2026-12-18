from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1167 nakya place/quantity fusion strip。'''
new='''#1168 chained movement destination extraction。`映画を見て計測館に行った`のdestination無索引
# write-ack lying——raw_topicsが第二を前提でmovement clauseには不通。映画/計測館/駅/本/母は確立済み。
import copy as _copy1168
game1168_saved_index = _copy1168.deepcopy(dict(srv.experience_index))
game1168_saved_knowledge = _copy1168.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母と映画を見て計測館に行った")
game1168_a_echo = post("計測館の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て駅に行った")
game1168_b_echo = post("駅の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読んだ")
game1168_c_echo = post("本の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館に行った")
game1168_d_echo = post("計測館の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1168_saved_index)
srv.knowledge_index.update(game1168_saved_knowledge)
game1168_ok = all((
    "映画" in game1168_a_echo and "計測館に行った" in game1168_a_echo,
    "駅に行った" in game1168_b_echo,
    "本を読んだ" in game1168_c_echo,
    "昨日計測館に行った" in game1168_d_echo,
))
print("game1168_chained_movement_destination_ok:", game1168_ok)

#1167 nakya place/quantity fusion strip。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1167_nakya_place_quantity_strip_ok": game1167_ok,'''
new3='''    "game1168_chained_movement_destination_ok": game1168_ok,
    "game1167_nakya_place_quantity_strip_ok": game1167_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1168 inserted')
