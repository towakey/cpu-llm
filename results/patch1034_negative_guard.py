from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    r"|(?:[0-9]+|[一二三四五六七八九十])(?:回|時間半|時間|分間|分半|分)"
'''
new='''    r"|(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|時間半|時間|分間|分半|分)"
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('negative guard patched')
