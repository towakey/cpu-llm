from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def negative_duration_quantity_object_event_parts(topic, event):
    parts = duration_quantity_object_event_parts(topic, event)
    return parts if parts and event_is_negative(event) else None


'''
new='''def negative_duration_quantity_object_event_parts(topic, event):
    parts = duration_quantity_object_event_parts(topic, event)
    return parts if parts and event_is_negative(event) else None


def positive_duration_quantity_object_event_parts(topic, event):
    parts = duration_quantity_object_event_parts(topic, event)
    return parts if parts and not event_is_negative(event) else None


'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''            old_positive_parts = (positive_length_quantity_event_parts(topic, old_event) or positive_duration_quantity_event_parts(topic, old_event)) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
'''
new='''            old_positive_object_parts = positive_duration_quantity_object_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_positive_object_parts:
                _old_object_parts, old_quantity, old_adjunct, old_bare = old_positive_object_parts
                input_quantity = input_adjunct = input_bare = input_prefix_bare = ""
                topic_ok = False
                if qc_object_duration_parts:
                    _qc_object_parts, input_quantity, input_adjunct, input_bare = qc_object_duration_parts
                    topic_ok = topic == qc_topic
                elif qc_parts:
                    input_quantity, input_adjunct, input_prefix_bare = split_event_action_quantity(qc_parts[0])
                    input_bare = qc_parts[1]
                    topic_ok = True
                input_time = event_time_prefix(qc_event)
                same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                same_action = correction_action_matches(input_bare, old_bare)
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if (
                    topic_ok and same_time and same_action and adjunct_ok
                    and input_quantity and input_quantity != old_quantity
                    and not input_prefix_bare
                    and same_quantity_unit_class(input_quantity, old_quantity)
                ):
                    new_event = quantity_corrected_object_event(topic, old_event, old_adjunct, input_quantity, input_bare)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            old_positive_parts = (positive_length_quantity_event_parts(topic, old_event) or positive_duration_quantity_event_parts(topic, old_event)) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1051 applied')
