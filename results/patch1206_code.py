from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    # decimal .5 duration (`2.5時間`) is exactly 時間半 — meaning-preserving conversion;'''
assert s.count(old)==1
s=s.replace(old,'''    # かけて duration (`2時間かけて泳いだ`): duration-use of かける — the time spent is the
    # same duration assertion, and verb-use かけて (眼鏡を) never follows a time quantity
    text = re.sub(r"((?:[0-9０-９]+|[一二三四五六七八九十]{1,3})(?:時間|分|時間半))かけて", r"\\1", text)
    # decimal .5 duration (`2.5時間`) is exactly 時間半 — meaning-preserving conversion;''',1)
p.write_text(s)
print('code1206 applied')
