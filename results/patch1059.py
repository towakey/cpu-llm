from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# helper next to negative_duration_quantity_event_parts
old='''def negative_duration_quantity_event_parts(topic, event):
    parts = duration_quantity_intransitive_event_parts(topic, event)
    return parts if parts and event_is_negative(event) else None
'''
new='''def negative_duration_quantity_event_parts(topic, event):
    parts = duration_quantity_intransitive_event_parts(topic, event)
    return parts if parts and event_is_negative(event) else None


def negative_duration_quantity_suru_event_parts(topic, event):
    if not event or event_is_future(event) or not event_is_negative(event):
        return None
    parts = suru_event_action_parts(topic, event)
    if not parts:
        return None
    quantity, adjunct, bare = split_event_action_quantity(parts[0])
    if not quantity or not TIME_DURATION_QUANTITY_FULL_RE.fullmatch(quantity) or bare:
        return None
    return parts, quantity, adjunct
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# input parse in negative pipeline
old2='''        qc_parts = intransitive_event_action_parts(qc_topic, qc_event)
        qc_movement_parts = movement_event_action_parts(qc_topic, qc_event)
        qc_object_duration_parts = negative_duration_quantity_object_event_parts(qc_topic, qc_event)
        if (qc_parts or qc_movement_parts or qc_object_duration_parts) and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
'''
new2='''        qc_parts = intransitive_event_action_parts(qc_topic, qc_event)
        qc_movement_parts = movement_event_action_parts(qc_topic, qc_event)
        qc_object_duration_parts = negative_duration_quantity_object_event_parts(qc_topic, qc_event)
        qc_suru_parts = suru_event_action_parts(qc_topic, qc_event)
        if (qc_parts or qc_movement_parts or qc_object_duration_parts or qc_suru_parts) and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
# target branch after negative movement branch (before positive movement section)
old3='''            old_positive_movement_parts = positive_movement_quantity_event_parts(topic, old_event) if topic and old_event and not event_is_future(old_event) and len(event_date_counts(old_event)) <= 1 else None
'''
new3='''            old_negative_suru_parts = negative_duration_quantity_suru_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_negative_suru_parts and qc_suru_parts and topic == qc_topic:
                old_parts, old_quantity, old_adjunct = old_negative_suru_parts
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_suru_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                same_action = past_action_surface_match(qc_suru_parts[1], old_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if (
                    same_time and same_action and adjunct_ok
                    and input_quantity and input_quantity != old_quantity
                    and not input_bare
                    and TIME_DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity)
                ):
                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            old_positive_movement_parts = positive_movement_quantity_event_parts(topic, old_event) if topic and old_event and not event_is_future(old_event) and len(event_date_counts(old_event)) <= 1 else None
'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('patched1059')
