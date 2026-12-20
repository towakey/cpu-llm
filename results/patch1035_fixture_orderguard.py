from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''    srv.parse_event_write("昨日測距紐を２０メートル買った") == ("測距紐", "昨日測距紐を２０メートル買った"),
    srv.parse_event_write_discourse("十十メートル泳いだ") is None,
'''
new='''    srv.parse_event_write("昨日測距紐を２０メートル買った") == ("測距紐", "昨日測距紐を２０メートル買った"),
    srv.parse_event_write("昨日20キログラム測距紐を買った") == ("測距紐", "昨日測距紐を20キログラム買った"),
    srv.parse_event_write_discourse("十十メートル泳いだ") is None,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('ordering guard fixture added')
