from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''srv.experience_index.clear()
post("昨日3分間泳いだ")
'''
new='''srv.experience_index.clear()
post("昨日補修紐を2メートル買った")
game1023_object_ack = post("いや、3メートルだけ")
game1023_object_new = post("昨日補修紐を3メートル買った？")
game1023_object_plain = post("昨日補修紐買った？")
game1023_object_state = srv.experience_index.get("補修紐") == ["昨日補修紐を3メートル買った"]
srv.experience_index.clear()
post("昨日3分間泳いだ")
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    and game1023_potential_state
    and game1023_duration_state
'''
new='''    and game1023_potential_state
    and game1023_object_state
    and game1023_duration_state
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    and game1023_potential_plain == "昨日50メートル泳げた。"
    and game1023_duration_ack == "はい。"
'''
new='''    and game1023_potential_plain == "昨日50メートル泳げた。"
    and game1023_object_ack == "はい。"
    and game1023_object_new == "昨日補修紐を3メートル買った。"
    and game1023_object_plain == "昨日補修紐を3メートル買った。"
    and game1023_duration_ack == "はい。"
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('object fixture patched')
