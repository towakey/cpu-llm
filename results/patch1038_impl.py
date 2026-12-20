from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''            qc_parts = intransitive_event_action_parts(qc_topic, qc_event)
            qc_object_parts = object_event_action_parts(qc_topic, qc_event)
            qc_suru_parts = suru_event_action_parts(qc_topic, qc_event)
        else:
            qc_topic, qc_event = None, raw_rest
            qc_parts = qc_object_parts = qc_suru_parts = None
        if (qc_parts or qc_object_parts or qc_suru_parts or qc_suru_quantity) and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
'''
new='''            qc_parts = intransitive_event_action_parts(qc_topic, qc_event)
            qc_object_parts = object_event_action_parts(qc_topic, qc_event)
            qc_suru_parts = suru_event_action_parts(qc_topic, qc_event)
            qc_movement_parts = movement_event_action_parts(qc_topic, qc_event)
        else:
            qc_topic, qc_event = None, raw_rest
            qc_parts = qc_object_parts = qc_suru_parts = qc_movement_parts = None
        if (qc_parts or qc_object_parts or qc_suru_parts or qc_movement_parts or qc_suru_quantity) and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
    replacement = EVENT_REPLACEMENT_RE.fullmatch(rest)
'''
new='''                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            old_movement_parts = movement_event_action_parts(topic, old_event) if topic and old_event and not event_is_negative(old_event) and not event_is_future(old_event) and len(event_date_counts(old_event)) <= 1 else None
            if old_movement_parts and qc_movement_parts and topic == qc_topic:
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_movement_parts[0])
                old_quantity, old_adjunct, old_bare = split_event_action_quantity(old_movement_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not input_time or input_time == event_time_prefix(old_event)
                same_action = past_action_surface_match(qc_movement_parts[1], old_movement_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if (
                    same_time and same_action and adjunct_ok
                    and input_quantity and old_quantity and input_quantity != old_quantity
                    and not input_bare and not old_bare
                    and LENGTH_QUANTITY_FULL_RE.fullmatch(input_quantity)
                    and LENGTH_QUANTITY_FULL_RE.fullmatch(old_quantity)
                ):
                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
    replacement = EVENT_REPLACEMENT_RE.fullmatch(rest)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('movement correction inserted')
