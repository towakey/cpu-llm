from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''BARE_COUNT_CORRECTION_RE = re.compile(
    r"^(?P<count>[0-9]+|[一二三四五六七八九十])回(?:だけ|のみ|だった|でした|です|だ)(?:です|だ)?。?$"
)
'''
new='''BARE_COUNT_CORRECTION_RE = re.compile(
    r"^(?P<count>[0-9]+|[一二三四五六七八九十])回(?:だけ|のみ|だった|でした|です|だ|した|しました)(?:です|だ)?。?$"
)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    if parsed and DURATION_QUANTITY_FULL_RE.fullmatch(parsed[0]) and "を" not in parsed[1] and re.search(r"(?:した|しました)(?:の)?。?$", parsed[1]):
        return None
'''
new='''    if parsed and DURATION_QUANTITY_FULL_RE.fullmatch(parsed[0]) and "を" not in parsed[1] and re.search(r"(?:した|しました)(?:の)?。?$", parsed[1]):
        return None
    # objectless count+する (`5回した`) has no retrievable activity topic either; the
    # drop-wo frame otherwise splits it into the nonsense object write `5を回した`
    if parsed and re.fullmatch(r"[0-9０-９一二三四五六七八九十百千万]+", parsed[0]) and re.search(r"を.*回(?:した|しました)(?:の)?。?$", parsed[1]):
        return None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('impl patched')
