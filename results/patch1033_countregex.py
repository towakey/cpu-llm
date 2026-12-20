from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''COUNT_QUANTITY_RE = re.compile(r"(?:[0-9]+|[一二三四五六七八九十])回")
'''
new='''COUNT_QUANTITY_RE = re.compile(EVENT_COUNT_NUMBER_CORE + r"回")
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    match = re.search(r"(?:[0-9]+|[一二三四五六七八九十])回$", text)
'''
new='''    match = re.search(EVENT_COUNT_NUMBER_CORE + r"回$", text)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('count regex patched')
