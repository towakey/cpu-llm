from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def positive_length_quantity_event_parts(topic, event):
    parts = length_quantity_intransitive_event_parts(topic, event)
    return parts if parts and not event_is_negative(event) else None


'''
new='''def positive_length_quantity_event_parts(topic, event):
    parts = length_quantity_intransitive_event_parts(topic, event)
    return parts if parts and not event_is_negative(event) else None


def positive_duration_quantity_event_parts(topic, event):
    parts = duration_quantity_intransitive_event_parts(topic, event)
    return parts if parts and not event_is_negative(event) else None


'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''            old_positive_parts = positive_length_quantity_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_positive_parts and topic == qc_topic:
                old_parts, _old_quantity, old_adjunct = old_positive_parts
'''
new='''            old_positive_parts = (positive_length_quantity_event_parts(topic, old_event) or positive_duration_quantity_event_parts(topic, old_event)) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_positive_parts and topic == qc_topic:
                old_parts, old_quantity, old_adjunct = old_positive_parts
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''            old_positive_parts = (positive_length_quantity_event_parts(topic, old_event) or positive_duration_quantity_event_parts(topic, old_event)) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_positive_parts and topic == qc_topic:
                old_parts, old_quantity, old_adjunct = old_positive_parts
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                same_action = correction_action_matches(qc_parts[1], old_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if (
                    same_time and same_action and adjunct_ok
                    and input_quantity and not input_bare
                    and LENGTH_QUANTITY_FULL_RE.fullmatch(input_quantity)
                ):
'''
new='''            old_positive_parts = (positive_length_quantity_event_parts(topic, old_event) or positive_duration_quantity_event_parts(topic, old_event)) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_positive_parts and topic == qc_topic:
                old_parts, old_quantity, old_adjunct = old_positive_parts
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                same_action = correction_action_matches(qc_parts[1], old_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if (
                    same_time and same_action and adjunct_ok
                    and input_quantity and not input_bare
                    and same_quantity_unit_class(input_quantity, old_quantity)
                ):
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
