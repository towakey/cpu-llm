from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''    not srv.BARE_DURATION_CORRECTION_RE.fullmatch("二十時間だけ"),
    not srv.ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch("二十個"),
'''
new='''    bool(srv.BARE_DURATION_CORRECTION_RE.fullmatch("二十時間だけ")),
    bool(srv.BARE_DURATION_CORRECTION_RE.fullmatch("２０分だけ")),
    bool(srv.ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch("二十時間")),
    not srv.ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch("二十個"),
'''
assert s.count(old)==1
p.write_text(s.replace(old,new,1))
print('1035 parse expectations updated for #1040 coverage')
