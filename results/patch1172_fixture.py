from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1171 mid-chain movement destination extraction。'''
new='''#1172 quantity-led chain early parse。`昨日2時間泳いで寝た`のquantity relocation意味変更corruption
# (`泳いで2時間寝た`=2時間睡眠の虚偽assert)と`3回泳いで寝た`の`3回を`fake object garbage化を
# verbatim early parseでclosure。泳ぎ/寝/走りは確立済み。
import copy as _copy1172
game1172_saved_index = _copy1172.deepcopy(dict(srv.experience_index))
game1172_saved_knowledge = _copy1172.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日2時間泳いで寝た")
game1172_a_surface = srv.experience_index.get("泳ぎ")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日3回泳いで寝た")
game1172_b_surface = srv.experience_index.get("泳ぎ")
game1172_b_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日泳いで寝た")
game1172_c_echo = post("泳ぎの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1172_saved_index)
srv.knowledge_index.update(game1172_saved_knowledge)
game1172_ok = all((
    game1172_a_surface == ["昨日2時間泳いで寝た"],
    game1172_b_surface == ["昨日3回泳いで寝た"],
    "3回" not in game1172_b_keys,
    game1172_c_echo == "昨日泳いで寝た。",
))
print("game1172_quantity_led_chain_ok:", game1172_ok)

#1171 mid-chain movement destination extraction。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1171_midchain_movement_dest_ok": game1171_ok,'''
new3='''    "game1172_quantity_led_chain_ok": game1172_ok,
    "game1171_midchain_movement_dest_ok": game1171_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1172 inserted')
