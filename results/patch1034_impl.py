from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''EVENT_COUNT_NUMBER_CORE = r"(?:[0-9]+|[一二三四五六七八九十百千万]+)"
'''
new='''EVENT_COUNT_NUMBER_CORE = r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)"
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fullwidth core patched')
