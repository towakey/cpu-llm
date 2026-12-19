from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''EVENT_FREQUENCY_LEAD = r"(?:よく|たまに|時々|いつも|たいてい)"'''
assert s.count(old)==1
s=s.replace(old,'''EVENT_FREQUENCY_LEAD = r"(?:よく|たまに|時々|ときどき|いつも|たいてい)"''',1)
old2='''|たまに|時々|いつも|たいてい|必ず|きっと)'''
assert s.count(old2)==1
s=s.replace(old2,'''|たまに|時々|ときどき|いつも|たいてい|必ず|きっと)''',1)
p.write_text(s)
print('code1202 applied')
