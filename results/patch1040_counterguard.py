from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='r"(?:" + EVENT_TIME_PATTERN + r"[、は]?)?" + r"(?:[0-9]+|[一二三四五六七八九十])(?:冊|個|枚|本|曲|つ|種類)",'
new='r"(?:" + EVENT_TIME_PATTERN + r"[、は]?)?" + r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:冊|個|枚|本|曲|つ|種類)",'
assert s.count(old)==1
p.write_text(s.replace(old,new,1))
print('pre-object counter ambiguity guard widened')
