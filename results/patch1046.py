from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        time_word = negative_write_time(intransitive)
        quantity = intransitive.groupdict().get("quantity") or ""
        if time_word is None or (quantity and not LENGTH_QUANTITY_FULL_RE.fullmatch(quantity)):
            return None
'''
new='''        time_word = negative_write_time(intransitive)
        quantity = intransitive.groupdict().get("quantity") or ""
        quantity_ok = wellformed_full_quantity(quantity, LENGTH_QUANTITY_FULL_RE) or wellformed_full_quantity(quantity, TIME_DURATION_QUANTITY_FULL_RE)
        if time_word is None or (quantity and not quantity_ok):
            return None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        if movement_negative:
            movement_parts = movement_event_action_parts(movement_negative[0], movement_negative[1])
            movement_quantity = split_event_action_quantity(movement_parts[0] if movement_parts else "")[0]
            if movement_quantity and wellformed_full_quantity(movement_quantity, TIME_DURATION_QUANTITY_FULL_RE):
                return movement_negative
'''
new='''        if movement_negative:
            movement_parts = movement_event_action_parts(movement_negative[0], movement_negative[1]) or intransitive_event_action_parts(movement_negative[0], movement_negative[1])
            movement_quantity = split_event_action_quantity(movement_parts[0] if movement_parts else "")[0]
            if movement_quantity and wellformed_full_quantity(movement_quantity, TIME_DURATION_QUANTITY_FULL_RE):
                return movement_negative
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
