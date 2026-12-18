from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    if re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)日", topic):
        return None'''
new='''    if re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)日", topic):
        return None
    # explicit duration units as object topic: the positive frames extract `3日間`/`2週間`
    # as quantities, but the negative intransitive frame has no quantity slot and falls
    # through to the object frame — `昨日3日間走らなかった` corrupted into `昨日3日間を走らなかった`
    # under fake topic `3日間`, denying the run from `走り` (write-ack lying). honest-None
    # beats corruption; negative long-duration coverage is a unit-list unification backlog
    if re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:日間|週間|ヶ月間|か月間)", topic):
        return None'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1150 applied')
