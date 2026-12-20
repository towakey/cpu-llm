from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def positive_length_quantity_event_parts(topic, event):
    parts = length_quantity_intransitive_event_parts(topic, event)
    return parts if parts and not event_is_negative(event) else None


'''
new='''def positive_movement_quantity_event_parts(topic, event):
    parts = movement_event_action_parts(topic, event)
    if not parts or event_is_negative(event):
        return None
    quantity, adjunct, bare = split_event_action_quantity(parts[0])
    if not quantity or bare or not (LENGTH_QUANTITY_FULL_RE.fullmatch(quantity) or TIME_DURATION_QUANTITY_FULL_RE.fullmatch(quantity)):
        return None
    return parts, quantity, adjunct


def quantity_corrected_movement_event(old_event, old_adjunct, input_quantity, topic, input_action):
    return event_time_prefix(old_event) + old_adjunct + input_quantity + topic + input_action


def positive_length_quantity_event_parts(topic, event):
    parts = length_quantity_intransitive_event_parts(topic, event)
    return parts if parts and not event_is_negative(event) else None


'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''            old_positive_parts = positive_length_quantity_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
'''
new='''            old_positive_movement_parts = positive_movement_quantity_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_positive_movement_parts and qc_movement_parts and topic == qc_topic:
                old_parts, old_quantity, old_adjunct = old_positive_movement_parts
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_movement_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                same_action = correction_action_matches(qc_movement_parts[1], old_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                same_quantity_class = (
                    (TIME_DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity) and TIME_DURATION_QUANTITY_FULL_RE.fullmatch(old_quantity))
                    or (LENGTH_QUANTITY_FULL_RE.fullmatch(input_quantity) and LENGTH_QUANTITY_FULL_RE.fullmatch(old_quantity))
                )
                if (
                    same_time and same_action and adjunct_ok and same_quantity_class
                    and input_quantity and input_quantity != old_quantity and not input_bare
                ):
                    new_event = quantity_corrected_movement_event(old_event, old_adjunct, input_quantity, topic, qc_movement_parts[1])
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            old_positive_parts = positive_length_quantity_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
