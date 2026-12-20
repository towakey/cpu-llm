from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        qc_topic, qc_event = quantity_correction_write
        qc_parts = intransitive_event_action_parts(qc_topic, qc_event)
        if qc_parts and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
            topic, old_event, target_date = bare_correction_target()
'''
new='''        qc_topic, qc_event = quantity_correction_write
        qc_parts = intransitive_event_action_parts(qc_topic, qc_event)
        qc_object_parts = object_event_action_parts(qc_topic, qc_event)
        if (qc_parts or qc_object_parts) and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
            topic, old_event, target_date = bare_correction_target()
            old_object_parts = object_event_action_parts(topic, old_event) if topic and old_event and not event_is_negative(old_event) and not event_is_future(old_event) and len(event_date_counts(old_event)) <= 1 else None
            if old_object_parts:
                target_quantity, target_action_adjunct, target_action = split_event_action_quantity(old_object_parts[1])
                if qc_object_parts:
                    input_quantity, input_action_adjunct, input_bare = split_event_action_quantity(qc_object_parts[1])
                    input_adjunct = qc_object_parts[0]
                    input_action = input_bare
                    input_prefix_bare = ""
                    topic_ok = qc_topic == topic
                elif qc_parts:
                    input_quantity, input_adjunct, input_prefix_bare = split_event_action_quantity(qc_parts[0])
                    input_action = qc_parts[1]
                    input_action_adjunct = ""
                    topic_ok = True
                else:
                    input_quantity = input_adjunct = input_action = input_action_adjunct = input_prefix_bare = ""
                    topic_ok = False
                input_time = event_time_prefix(qc_event)
                same_time = not input_time or input_time == event_time_prefix(old_event)
                same_action = past_action_surface_match(input_action, target_action)
                adjunct_ok = not input_adjunct or input_adjunct == old_object_parts[0]
                if (
                    topic_ok and same_time and same_action and adjunct_ok
                    and input_quantity and target_quantity and input_quantity != target_quantity
                    and not input_prefix_bare and not input_action_adjunct and not target_action_adjunct
                    and DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity)
                    and DURATION_QUANTITY_FULL_RE.fullmatch(target_quantity)
                ):
                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('object correction patched')
