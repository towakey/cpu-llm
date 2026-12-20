from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    value = match.group("value")
    if re.search(r"(?:と思う|と思います|かもしれない|かも|けど|けれど|がいい|らしい|はず)", value):
        return None
'''
new='''    value = match.group("value")
    if re.search(r"(?:と思う|と思います|かもしれない|かも|けど|けれど|がいい|らしい|はず)", value):
        return None
    if match.group("name").endswith("の") and re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)回(?:だけ|のみ)?", value):
        return None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('count-cleft fact guard inserted')
