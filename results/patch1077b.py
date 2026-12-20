from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    # movement + object chains (`カフェに行ってコーヒーを飲んだ`) need true multi-event parsing;
    # reject them instead of letting the place regex swallow the movement clause into the topic
    if re.search(r"(?:に|へ)(?:行って|来て|帰って|向かって)[^。]*を", normalized):
        return None
'''
new='''    # movement + object chains (`カフェに行ってコーヒーを飲んだ`) now parse as true multi-event
    # writes in parse_movement_object_chain_write — the destination keys primary and the object
    # compound-indexes, so the old reject guard would only shadow coverage
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1077b applied')
