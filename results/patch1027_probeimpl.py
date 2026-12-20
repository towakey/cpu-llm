from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    quantity_correction_write = parse_event_write(raw_rest)
    if quantity_correction_write and not event_is_negative(quantity_correction_write[1]) and not event_is_future(quantity_correction_write[1]):
        qc_topic, qc_event = quantity_correction_write
        qc_parts = intransitive_event_action_parts(qc_topic, qc_event)
        qc_object_parts = object_event_action_parts(qc_topic, qc_event)
        if (qc_parts or qc_object_parts) and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
'''
new='''    quantity_correction_write = parse_event_write(raw_rest)
    qc_suru_time = event_time_prefix(raw_rest)
    qc_suru_quantity, qc_suru_adjunct, qc_suru_action = split_event_action_quantity(raw_rest[len(qc_suru_time):])
    if not qc_suru_quantity or qc_suru_action not in ("した", "しました"):
        qc_suru_quantity = ""
    quantity_correction_positive = quantity_correction_write and not event_is_negative(quantity_correction_write[1]) and not event_is_future(quantity_correction_write[1])
    if quantity_correction_positive or qc_suru_quantity:
        if quantity_correction_positive:
            qc_topic, qc_event = quantity_correction_write
            qc_parts = intransitive_event_action_parts(qc_topic, qc_event)
            qc_object_parts = object_event_action_parts(qc_topic, qc_event)
        else:
            qc_topic, qc_event = None, raw_rest
            qc_parts = qc_object_parts = None
        if (qc_parts or qc_object_parts or qc_suru_quantity) and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''                elif qc_parts:
                    input_quantity, input_adjunct, input_prefix_bare = split_event_action_quantity(qc_parts[0])
                    input_action = qc_parts[1]
                    input_action_adjunct = ""
                    topic_ok = True
                else:
'''
new='''                elif qc_parts:
                    input_quantity, input_adjunct, input_prefix_bare = split_event_action_quantity(qc_parts[0])
                    input_action = qc_parts[1]
                    input_action_adjunct = ""
                    topic_ok = True
                elif qc_suru_quantity:
                    input_quantity, input_adjunct, input_action = qc_suru_quantity, qc_suru_adjunct, qc_suru_action
                    input_action_adjunct = input_prefix_bare = ""
                    topic_ok = True
                else:
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('suru objectless correction patched')
