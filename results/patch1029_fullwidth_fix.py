from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''            if re.match(r"^[０-９]+回", topic):
                suru = None
                topic = ""
'''
new='''            if re.match(r"^[０-９]+回", topic):
                return None
'''
assert s.count(old)==1
p.write_text(s.replace(old,new,1))
print('fixed')
