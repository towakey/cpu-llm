from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        if "て" in dest or "で" in dest or not dest:
            dest = ""'''
new='''        # purpose stems (`砕氷船を見に行かなかった` — the に is the purpose marker, not a
        # destination particle): the purpose branch owns those surfaces; a stem capture here
        # is the verb fragment `見`, never a place
        if dest in PURPOSE_MASU_STEMS:
            dest = ""
        if "て" in dest or "で" in dest or not dest:
            dest = ""'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1080d applied')
