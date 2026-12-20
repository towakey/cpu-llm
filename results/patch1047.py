from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def negative_length_quantity_event_parts(topic, event):
    parts = length_quantity_intransitive_event_parts(topic, event)
    return parts if parts and event_is_negative(event) else None


'''
new='''def negative_length_quantity_event_parts(topic, event):
    parts = length_quantity_intransitive_event_parts(topic, event)
    return parts if parts and event_is_negative(event) else None


def duration_quantity_intransitive_event_parts(topic, event):
    if not event or event_is_future(event):
        return None
    parts = intransitive_event_action_parts(topic, event)
    if not parts:
        return None
    quantity, adjunct, bare = split_event_action_quantity(parts[0])
    if not quantity or not TIME_DURATION_QUANTITY_FULL_RE.fullmatch(quantity) or bare:
        return None
    return parts, quantity, adjunct


def negative_duration_quantity_event_parts(topic, event):
    parts = duration_quantity_intransitive_event_parts(topic, event)
    return parts if parts and event_is_negative(event) else None


def same_quantity_unit_class(left, right):
    return bool(
        (TIME_DURATION_QUANTITY_FULL_RE.fullmatch(left) and TIME_DURATION_QUANTITY_FULL_RE.fullmatch(right))
        or (LENGTH_QUANTITY_FULL_RE.fullmatch(left) and LENGTH_QUANTITY_FULL_RE.fullmatch(right))
    )


'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        if event_is_negative(old_event):
            negative_parts = negative_length_quantity_event_parts(topic, old_event)
            if not negative_parts or not LENGTH_QUANTITY_FULL_RE.fullmatch(duration):
                return None
'''
new='''        if event_is_negative(old_event):
            negative_parts = negative_length_quantity_event_parts(topic, old_event) or negative_duration_quantity_event_parts(topic, old_event)
            if not negative_parts or not same_quantity_unit_class(duration, negative_parts[1]):
                return None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        if (qc_parts or qc_movement_parts) and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
            topic, old_event, target_date = bare_correction_target()
            old_negative_parts = negative_length_quantity_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
'''
new='''        if (qc_parts or qc_movement_parts) and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
            topic, old_event, target_date = bare_correction_target()
            old_negative_parts = (negative_length_quantity_event_parts(topic, old_event) or negative_duration_quantity_event_parts(topic, old_event)) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''                if (
                    same_time and same_action and adjunct_ok
                    and input_quantity and input_quantity != old_quantity
                    and not input_bare
                    and LENGTH_QUANTITY_FULL_RE.fullmatch(input_quantity)
                ):
                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
'''
new='''                if (
                    same_time and same_action and adjunct_ok
                    and input_quantity and input_quantity != old_quantity
                    and not input_bare
                    and same_quantity_unit_class(input_quantity, old_quantity)
                ):
                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
