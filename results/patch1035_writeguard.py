from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def valid_positive_count_write(event):
    if event_is_negative(event) or event_is_future(event):
        return True
    return all(
        (count_quantity_value(match.group(0)) or 0) > 0
        for match in re.finditer(EVENT_COUNT_NUMBER_CORE + r"回", event)
    )
'''
new='''def valid_positive_quantity_write(event):
    if event_is_negative(event) or event_is_future(event):
        return True
    if not all(
        (count_quantity_value(match.group(0)) or 0) > 0
        for match in re.finditer(EVENT_COUNT_NUMBER_CORE + r"回", event)
    ):
        return False
    for match in re.finditer(r"([0-9]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)", event):
        number_text = match.group(1)
        if not number_text.isdigit() and parse_count_text(number_text) <= 0:
            return False
    return True
'''
assert s.count(old)==1
s=s.replace(old,new,1)
assert s.count('valid_positive_count_write')==2
s=s.replace('valid_positive_count_write','valid_positive_quantity_write')
p.write_text(s)
print('quantity write guard patched')
