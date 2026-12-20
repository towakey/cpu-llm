from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    parsed = _parse_event_write_impl(content)
    if parsed and re.match(r"^[てで][一-龥々]", parsed[0]):
        return None
'''
new='''    parsed = _parse_event_write_impl(content)
    if parsed and re.match(r"^[てで][一-龥々]", parsed[0]):
        return None
    # objectless duration+する (`3時間した`) has no retrievable activity topic; the duration
    # itself is not the thing done. correction parsing handles it as contextual input instead
    if parsed and DURATION_QUANTITY_FULL_RE.fullmatch(parsed[0]) and "を" not in parsed[1] and re.search(r"(?:した|しました)(?:の)?。?$", parsed[1]):
        return None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('duration suru guard patched')
