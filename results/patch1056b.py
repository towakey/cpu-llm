from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        if drop_wo:
            drop_count = drop_wo.group("topic") + (drop_wo.groupdict().get("quantity_late") or "")
            if (re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)回", drop_count) or LENGTH_QUANTITY_FULL_RE.fullmatch(drop_count)) and drop_wo.group("action") in ("確認した", "確認しました", "予約した", "予約しました", "やった", "やりました"):
                drop_wo = None
'''
new='''        if drop_wo:
            drop_count = drop_wo.group("topic") + (drop_wo.groupdict().get("quantity_late") or "")
            if (re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)回", drop_count) or LENGTH_QUANTITY_FULL_RE.fullmatch(drop_count)) and drop_wo.group("action") in ("確認した", "確認しました", "予約した", "予約しました", "やった", "やりました"):
                drop_wo = None
            # duration-first objectless steals (`2時間確認した`/`30分練習した`/`3時間半予約した`):
            # the duration either fuses into the topic whole, digit-splits across topic+quantity_late,
            # or splits across quantity+topic (`3時間`+`半`). no real object consists solely of
            # quantity fragments, so discard regardless of action — suru reparse owns dual stems,
            # other verbs fall honest-None instead of writing `間を確認した`-class corruption
            drop_duration = (drop_wo.groupdict().get("quantity") or "") + drop_count
            if drop_wo and DURATION_QUANTITY_FULL_RE.fullmatch(drop_duration):
                drop_wo = None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched1056b')
