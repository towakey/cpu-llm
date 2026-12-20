from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''srv.experience_index.clear()
game1033_object_write = post("昨日二十回査収票を割った")
'''
new='''srv.experience_index.clear()
post("昨日二十回測量暗記した")
game1033_full_correction_ack = post("いや、二十五回測量暗記した")
game1033_full_correction_recall = post("測量暗記の経験は？")
game1033_full_correction_state = srv.experience_index.get("__counts__", {}).get("昨日二十回測量暗記した") == 25 and len(srv.experience_index.get("測量暗記", [])) == 1
srv.experience_index.clear()
game1033_object_write = post("昨日二十回査収票を割った")
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    and game1033_intrans_state and game1033_correction_state and game1033_object_state and game1033_movement_state and game1033_drop_state
'''
new='''    and game1033_intrans_state and game1033_correction_state and game1033_full_correction_state and game1033_object_state and game1033_movement_state and game1033_drop_state
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    and game1033_correction_ack == "はい。" and game1033_correction_recall == "昨日25回測量暗記した。"
'''
new='''    and game1033_correction_ack == "はい。" and game1033_correction_recall == "昨日25回測量暗記した。"
    and game1033_full_correction_ack == "はい。" and game1033_full_correction_recall == "昨日25回測量暗記した。"
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('full correction fixture patched')
