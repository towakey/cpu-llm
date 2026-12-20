from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
old='''memory scaling 49/49、CPU write avg 6ms/query avg 17ms
- 境界: full-action movement correction'''
new='''memory scaling 49/49、CPU write avg 6ms/query avg 17ms、ai-chat #1037/id949
- 境界: full-action movement correction'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
p=Path('docs/handover.md')
s=p.read_text()
old='full-action movement correctionと future exact quantity query は残る\n'
new='full-action movement correctionと future exact quantity query は残る ai-chat #1037/id949\n'
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('ai-chat id recorded')
