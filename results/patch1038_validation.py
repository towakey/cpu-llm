from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    negative_quantity_write = parse_event_write(raw_rest)
    negative_input_has_time = bool(re.match(EVENT_TIME_PATTERN, raw_rest))
'''
new='''    negative_quantity_write = parse_event_write(raw_rest)
    if negative_quantity_write and not valid_quantity_write(negative_quantity_write[1]):
        negative_quantity_write = None
    negative_input_has_time = bool(re.match(EVENT_TIME_PATTERN, raw_rest))
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        negative_quantity_write = parse_event_write("昨日" + raw_rest)
    if negative_quantity_write and event_is_negative(negative_quantity_write[1]) and not event_is_future(negative_quantity_write[1]):
'''
new='''        negative_quantity_write = parse_event_write("昨日" + raw_rest)
        if negative_quantity_write and not valid_quantity_write(negative_quantity_write[1]):
            negative_quantity_write = None
    if negative_quantity_write and event_is_negative(negative_quantity_write[1]) and not event_is_future(negative_quantity_write[1]):
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    quantity_correction_write = parse_event_write(raw_rest)
    qc_suru_time = event_time_prefix(raw_rest)
'''
new='''    quantity_correction_write = parse_event_write(raw_rest)
    if quantity_correction_write and not valid_quantity_write(quantity_correction_write[1]):
        quantity_correction_write = None
    qc_suru_time = event_time_prefix(raw_rest)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('quantity correction validation inserted')
