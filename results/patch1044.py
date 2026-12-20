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


def negative_movement_quantity_event_parts(topic, event):
    parts = movement_event_action_parts(topic, event)
    if not parts or not event_is_negative(event):
        return None
    quantity, adjunct, bare = split_event_action_quantity(parts[0])
    if not quantity or bare or not (LENGTH_QUANTITY_FULL_RE.fullmatch(quantity) or TIME_DURATION_QUANTITY_FULL_RE.fullmatch(quantity)):
        return None
    return parts, quantity, adjunct


'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''            old_positive_parts = positive_length_quantity_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
'''
new='''            old_negative_movement_parts = negative_movement_quantity_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            qc_movement_parts = movement_event_action_parts(qc_topic, qc_event)
            if old_negative_movement_parts and qc_movement_parts and topic == qc_topic:
                old_parts, old_quantity, old_adjunct = old_negative_movement_parts
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_movement_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                same_action = past_action_surface_match(qc_movement_parts[1], old_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                same_quantity_class = (
                    (TIME_DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity) and TIME_DURATION_QUANTITY_FULL_RE.fullmatch(old_quantity))
                    or (LENGTH_QUANTITY_FULL_RE.fullmatch(input_quantity) and LENGTH_QUANTITY_FULL_RE.fullmatch(old_quantity))
                )
                if (
                    same_time and same_action and adjunct_ok and same_quantity_class
                    and input_quantity and input_quantity != old_quantity and not input_bare
                ):
                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            old_positive_parts = positive_length_quantity_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
