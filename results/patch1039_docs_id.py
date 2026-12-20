from pathlib import Path
for name in ['docs/handover.md','docs/research-log.md']:
 p=Path(name);s=p.read_text()
 assert s.count('ai-chat #1039/pending')==1,(name,s.count('ai-chat #1039/pending'))
 p.write_text(s.replace('ai-chat #1039/pending','ai-chat #1039/id951',1))
print('ids updated')
