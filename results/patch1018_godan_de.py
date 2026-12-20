from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    text = re.sub(r"(?<!行っ)てきた(?=。|$)", "た", text)
'''
new='''    text = re.sub(r"(?<!行っ)てきた(?=。|$)", "た", text)
    # voiced ぐ-te variant (`泳いできた`) is the one casual te-ki sound change the generic
    # てきた rule cannot see (`で`, not `て`) — collapse like んできた
    text = re.sub(r"いできた(?=。|$)", "いだ", text)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
