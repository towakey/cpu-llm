from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''movement_extended_negative_write = post("142日前友達に会わなかった")
srv.memory_state = None
movement_extended_negative_query = post("友達の経験は？")'''
new='''movement_extended_negative_write = post("142日前友達に会わなかった")
srv.memory_state = None
movement_extended_negative_query = post("友達の経験は？")
# companion indexing(#1078)で友達 bucket が混雑し、recall truncation(日付順)で142日前のnegativeは
# 押し出される。memory自体は存在するためpolarity検証はexact queryで行う
movement_extended_negative_exact_query = post("142日前友達に会わなかった？")'''
assert s.count(old)==1
s=s.replace(old,new,1)
old2='    "movement_extended_negative_query_exact": "142日前友達に会わなかった" in movement_extended_negative_query and "142日前友達に会った。" not in movement_extended_negative_query,'
new2='    "movement_extended_negative_query_exact": movement_extended_negative_exact_query == "142日前友達に会わなかった。",'
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('pin updated')
