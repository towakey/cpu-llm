from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''srv.experience_index.clear()
post("昨日25メートル泳いだ")
game1023_time_ack = post("いや、昨日50メートル泳いだ")
'''
new='''srv.experience_index.clear()
post("昨日身長170cmだった")
game1023_measure_ack = post("いや、171cmだった")
game1023_measure_new = post("昨日身長171cmだった？")
game1023_measure_state = srv.experience_index.get("身長") == ["昨日身長171cmだった"]
srv.experience_index.clear()
post("昨日25メートル泳いだ")
game1023_time_ack = post("いや、昨日50メートル泳いだ")
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    and game1023_m_state
    and game1023_time_state
'''
new='''    and game1023_m_state
    and game1023_measure_state
    and game1023_time_state
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    and game1023_m_new == "昨日50m泳いだ。"
    and game1023_time_ack == "はい。"
'''
new='''    and game1023_m_new == "昨日50m泳いだ。"
    and game1023_measure_ack == "はい。"
    and game1023_measure_new == "昨日身長171cmだった。"
    and game1023_time_ack == "はい。"
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('measure fixture patched')
