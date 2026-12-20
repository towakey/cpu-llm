from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    if NEGATIVE_UNSUPPORTED_MODIFIER_RE.search(modifier_probe):
        quantity_negative = parse_negative_movement_write(normalized) or parse_negative_intransitive_write(normalized) or parse_negative_object_event_write(normalized)
        if quantity_negative:
            quantity_parts = movement_event_action_parts(quantity_negative[0], quantity_negative[1]) or intransitive_event_action_parts(quantity_negative[0], quantity_negative[1]) or object_event_action_parts(quantity_negative[0], quantity_negative[1])
'''
new='''    if NEGATIVE_UNSUPPORTED_MODIFIER_RE.search(modifier_probe):
        quantity_negative = parse_negative_movement_write(normalized) or parse_negative_intransitive_write(normalized) or parse_negative_object_event_write(normalized) or parse_negative_suru_write(normalized)
        if quantity_negative:
            quantity_parts = movement_event_action_parts(quantity_negative[0], quantity_negative[1]) or intransitive_event_action_parts(quantity_negative[0], quantity_negative[1]) or object_event_action_parts(quantity_negative[0], quantity_negative[1]) or suru_event_action_parts(quantity_negative[0], quantity_negative[1])
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched1058b')
