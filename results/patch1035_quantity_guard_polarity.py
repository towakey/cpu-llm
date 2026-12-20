from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def valid_positive_quantity_write(event):
    if event_is_negative(event) or event_is_future(event):
        return True
    if not all(
        (count_quantity_value(match.group(0)) or 0) > 0
        for match in re.finditer(EVENT_COUNT_NUMBER_CORE + r"回", event)
    ):
        return False
    for match in re.finditer(r"([0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)", event):
        number_text = match.group(1)
        if not number_text.isdigit() and parse_count_text(number_text) <= 0:
            return False
    return True
'''
new='''def valid_quantity_write(event):
    for match in re.finditer(r"([0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)", event):
        number_text = match.group(1)
        if not number_text.isdigit() and parse_count_text(number_text) <= 0:
            return False
    if event_is_negative(event) or event_is_future(event):
        return True
    return all(
        (count_quantity_value(match.group(0)) or 0) > 0
        for match in re.finditer(EVENT_COUNT_NUMBER_CORE + r"回", event)
    )
'''
assert s.count(old)==1
s=s.replace(old,new,1)
assert s.count('valid_positive_quantity_write')==2
s=s.replace('valid_positive_quantity_write','valid_quantity_write')
p.write_text(s)
print('quantity guard polarity fixed')
