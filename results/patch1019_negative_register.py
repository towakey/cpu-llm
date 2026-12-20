from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        if stem.endswith("てき") and casual == stem[:-1] + "こなかった":
            return True
'''
new='''        if stem.endswith("き") and stem[:-1].endswith(("て", "で")) and casual == stem[:-1] + "こなかった":
            return True
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
