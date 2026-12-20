from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        if drop_wo and drop_wo.group("topic") == "予約" and drop_wo.group("action").startswith("注文"):
            drop_wo = None
'''
new='''        if drop_wo and drop_wo.group("topic") == "予約" and drop_wo.group("action").startswith("注文"):
            drop_wo = None
        # count-first dual suru (`5回確認した`): the greedy object frame steals the count as
        # an object (`5回を確認した`), but occurrences are never confirmable/reservable objects.
        # reject so the later suru frame keeps the count as a quantity adjunct
        if drop_wo and count_quantity_value(drop_wo.group("topic")) is not None and drop_wo.group("action") in ("確認した", "確認しました", "予約した", "予約しました"):
            drop_wo = None
'''
assert s.count(old)==1
p.write_text(s.replace(old,new,1))
print('impl patched')
