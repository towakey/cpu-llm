from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        if drop_wo and count_quantity_value(drop_wo.group("topic")) is not None and drop_wo.group("action") in ("確認した", "確認しました", "予約した", "予約しました"):
            drop_wo = None
'''
new='''        if drop_wo:
            drop_count = drop_wo.group("topic") + (drop_wo.groupdict().get("quantity_late") or "")
            if count_quantity_value(drop_count) is not None and drop_wo.group("action") in ("確認した", "確認しました", "予約した", "予約しました"):
                drop_wo = None
'''
assert s.count(old)==1
p.write_text(s.replace(old,new,1))

p=Path('test_server_event_memory.py')
s=p.read_text()
old='''    srv.parse_event_write("昨日8回予約しました") == ("予約", "昨日8回予約しました"),
'''
new='''    srv.parse_event_write("昨日8回予約しました") == ("予約", "昨日8回予約しました"),
    srv.parse_event_write("昨日10回確認した") == ("確認", "昨日10回確認した"),
'''
assert s.count(old)==1
p.write_text(s.replace(old,new,1))
print('multidigit patched')
