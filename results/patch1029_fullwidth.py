from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''            if count_quantity_value(drop_count) is not None and drop_wo.group("action") in ("確認した", "確認しました", "予約した", "予約しました"):
                drop_wo = None
'''
new='''            if re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十])回", drop_count) and drop_wo.group("action") in ("確認した", "確認しました", "予約した", "予約しました"):
                drop_wo = None
'''
assert s.count(old)==1
p.write_text(s.replace(old,new,1))

p=Path('test_server_event_memory.py')
s=p.read_text()
old='''    srv.parse_event_write("昨日10回確認した") == ("確認", "昨日10回確認した"),
'''
new='''    srv.parse_event_write("昨日10回確認した") == ("確認", "昨日10回確認した"),
    srv.parse_event_write("２回確認した") is None,
'''
assert s.count(old)==1
p.write_text(s.replace(old,new,1))
print('fullwidth guard patched')
