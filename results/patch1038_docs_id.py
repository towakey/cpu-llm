from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
old='''memory scaling 49/49、CPU write avg 6ms/query avg 13ms
- 境界: bare malformed quantity correction'''
new='''memory scaling 49/49、CPU write avg 6ms/query avg 13ms、ai-chat #1038/id950
- 境界: bare malformed quantity correction'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
p=Path('docs/handover.md')
s=p.read_text()
old='bare malformed correctionとduration movement quantityは残る\n'
new='bare malformed correctionとduration movement quantityは残る ai-chat #1038/id950\n'
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('ai-chat id recorded')
