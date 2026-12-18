from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        clause_compound = bool(re.match(r"(?:に|る|よう|て(?:こ|き|く|行|い)|で(?:こ|き|行|い))", clause_tail))'''
new='''        clause_compound = bool(re.match(r"(?:に|る|よう|て(?:こ|き|く|行|い)|で(?:こ|き|行|い)|なかった|ませんでした|ない)", clause_tail))'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1103b applied')
