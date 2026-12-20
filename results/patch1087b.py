from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def is_fact_write(content):
    # interrogatives are not writes: `犬は何ですか？` matches the write shape as a substring
    # and would otherwise corrupt the knowledge with the question word as an aspect
    stripped = content.strip()'''
new='''def is_fact_write(content):
    # interrogatives are not writes: `犬は何ですか？` matches the write shape as a substring
    # and would otherwise corrupt the knowledge with the question word as an aspect
    # delete-intent shapes (`最後のは嘘`/`昨日のは嘘`) are never facts either: when the
    # correction pipeline cannot resolve them (empty memory, ambiguous target) the input
    # falls through here and would store the garbage fact `最後の=嘘` — acking a retraction
    # that never happened while polluting the knowledge index
    if BARE_DELETE_RE.fullmatch(content.strip()) or DATE_TOPIC_DELETE_RE.fullmatch(content.strip()) or DATE_DELETE_RE.fullmatch(content.strip()) or BARE_MULTI_DELETE_RE.fullmatch(content.strip()) or BARE_DELETE_ALL_RE.fullmatch(content.strip()):
        return False
    stripped = content.strip()'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1087b applied')
