from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
old='''negative length suruとobjectless `20メートルやった` は honest fallback、duration/counter objectless suru は残る
'''
new='''negative length suruとobjectless `20メートルやった` は honest fallback、duration/counter objectless suru は残る ai-chat #1036/id948
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
p=Path('docs/research-log.md')
s=p.read_text()
old='''memory scaling 49/49、CPU write avg 14ms/query avg 19ms
- 境界: duration/counter objectless suru'''
new='''memory scaling 49/49、CPU write avg 14ms/query avg 19ms、ai-chat #1036/id948
- 境界: duration/counter objectless suru'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('docs id patched')
