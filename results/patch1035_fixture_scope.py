from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''    srv.parse_event_write_discourse("十十メートル泳いだ") is None,
    srv.length_quantity_scope_key("二十メートル") == srv.length_quantity_scope_key("20メートル") == srv.length_quantity_scope_key("２０メートル"),
'''
new='''    srv.parse_event_write_discourse("十十メートル泳いだ") is None,
    not srv.BARE_DURATION_CORRECTION_RE.fullmatch("二十時間だけ"),
    not srv.ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch("二十個"),
    srv.length_quantity_scope_key("二十メートル") == srv.length_quantity_scope_key("20メートル") == srv.length_quantity_scope_key("２０メートル"),
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture scope assertions added')
