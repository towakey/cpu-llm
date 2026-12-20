from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    if "ながら" in first_object_prefix and not EVENT_NAGARA_CHAIN_RE.fullmatch(normalized):
        return None'''
new='''    # parse-success, not regex match: quantity-led stems/objects fail the chain parse and must
    # fall back to honest-None here — otherwise they leak into the general object frame and
    # index the fused `ながら`-containing surface as a fake topic behind a false ack
    if "ながら" in first_object_prefix and not parse_nagara_chain_write(normalized):
        return None'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1082c applied')
