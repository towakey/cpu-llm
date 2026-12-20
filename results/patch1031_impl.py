from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        # count-first dual suru (`5回確認した`): the greedy object frame steals the count as
        # an object (`5回を確認した`), but occurrences are never confirmable/reservable objects.
        # reject so the later suru frame keeps the count as a quantity adjunct
        if drop_wo:
            drop_count = drop_wo.group("topic") + (drop_wo.groupdict().get("quantity_late") or "")
            if re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十])回", drop_count) and drop_wo.group("action") in ("確認した", "確認しました", "予約した", "予約しました"):
                drop_wo = None
'''
new='''        # count-first dual suru/light-verb forms (`5回確認した`/`5回やった`): the greedy
        # object frame steals occurrences as an object. dual suru reparse is useful coverage;
        # objectless やった has no retrievable activity topic, so it falls honest-None
        if drop_wo:
            drop_count = drop_wo.group("topic") + (drop_wo.groupdict().get("quantity_late") or "")
            if re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十])回", drop_count) and drop_wo.group("action") in ("確認した", "確認しました", "予約した", "予約しました", "やった", "やりました"):
                drop_wo = None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    r"^(?P<count>[0-9]+|[一二三四五六七八九十])回(?:だけ|のみ|だった|でした|です|だ|した|しました)(?:です|だ)?。?$"
'''
new='''    r"^(?P<count>[0-9]+|[一二三四五六七八九十])回(?:だけ|のみ|だった|でした|です|だ|した|しました|やった|やりました)(?:です|だ)?。?$"
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('impl patched')
