from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def negative_duration_quantity_event_parts(topic, event):
    parts = duration_quantity_intransitive_event_parts(topic, event)
    return parts if parts and event_is_negative(event) else None


def same_quantity_unit_class(left, right):
'''
new='''def negative_duration_quantity_event_parts(topic, event):
    parts = duration_quantity_intransitive_event_parts(topic, event)
    return parts if parts and event_is_negative(event) else None


def duration_quantity_object_event_parts(topic, event):
    if not event or event_is_future(event):
        return None
    parts = object_event_action_parts(topic, event)
    if not parts:
        return None
    quantity, adjunct, bare = split_event_action_quantity(parts[0] + parts[1])
    if not quantity or not TIME_DURATION_QUANTITY_FULL_RE.fullmatch(quantity) or not bare:
        return None
    return parts, quantity, adjunct, bare


def negative_duration_quantity_object_event_parts(topic, event):
    parts = duration_quantity_object_event_parts(topic, event)
    return parts if parts and event_is_negative(event) else None


def same_quantity_unit_class(left, right):
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''def quantity_corrected_intransitive_event(old_event, old_adjunct, input_quantity, input_action):
    return event_time_prefix(old_event) + old_adjunct + input_quantity + input_action
'''
new='''def quantity_corrected_intransitive_event(old_event, old_adjunct, input_quantity, input_action):
    return event_time_prefix(old_event) + old_adjunct + input_quantity + input_action


def quantity_corrected_object_event(topic, old_event, old_adjunct, input_quantity, input_action):
    time_word = event_time_prefix(old_event)
    rest = old_event[len(time_word):]
    object_prefix, marker, _old_action = rest.rpartition(topic + "を")
    if not marker:
        return None
    return time_word + object_prefix + topic + "を" + old_adjunct + input_quantity + input_action
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        if event_is_negative(old_event):
            negative_parts = negative_length_quantity_event_parts(topic, old_event) or negative_duration_quantity_event_parts(topic, old_event)
            if not negative_parts or not same_quantity_unit_class(duration, negative_parts[1]):
                return None
'''
new='''        if event_is_negative(old_event):
            negative_parts = negative_length_quantity_event_parts(topic, old_event) or negative_duration_quantity_event_parts(topic, old_event) or negative_duration_quantity_object_event_parts(topic, old_event)
            if not negative_parts or not same_quantity_unit_class(duration, negative_parts[1]):
                return None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        qc_parts = intransitive_event_action_parts(qc_topic, qc_event)
        qc_movement_parts = movement_event_action_parts(qc_topic, qc_event)
        if (qc_parts or qc_movement_parts) and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
'''
new='''        qc_parts = intransitive_event_action_parts(qc_topic, qc_event)
        qc_movement_parts = movement_event_action_parts(qc_topic, qc_event)
        qc_object_duration_parts = negative_duration_quantity_object_event_parts(qc_topic, qc_event)
        if (qc_parts or qc_movement_parts or qc_object_duration_parts) and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
'''
assert s.count(old)==1
s=s.replace(old,new,1)
marker='''            old_negative_movement_parts = negative_movement_quantity_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
'''
insert='''            old_negative_object_parts = negative_duration_quantity_object_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_negative_object_parts:
                _old_object_parts, old_quantity, old_adjunct, old_bare = old_negative_object_parts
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
                same_action = past_action_surface_match(input_bare, old_bare)
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if (
                    topic_ok and same_time and same_action and adjunct_ok
                    and input_quantity and input_quantity != old_quantity
                    and not input_prefix_bare
                    and same_quantity_unit_class(input_quantity, old_quantity)
                ):
                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
'''
assert s.count(marker)==1
s=s.replace(marker,insert+marker,1)
old='''            old_negative_parts = negative_length_quantity_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_negative_parts and topic == qc_topic:
'''
new='''            old_negative_object_parts = negative_duration_quantity_object_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_negative_object_parts:
                _old_object_parts, old_quantity, old_adjunct, old_bare = old_negative_object_parts
                qc_input_object_parts = duration_quantity_object_event_parts(qc_topic, qc_event) if qc_object_parts else None
                input_quantity = input_adjunct = input_action = input_prefix_bare = ""
                topic_ok = False
                if qc_input_object_parts:
                    _qc_input_parts, input_quantity, input_adjunct, input_action = qc_input_object_parts
                    topic_ok = topic == qc_topic
                elif qc_parts:
                    input_quantity, input_adjunct, input_prefix_bare = split_event_action_quantity(qc_parts[0])
                    input_action = qc_parts[1]
                    topic_ok = True
                input_time = event_time_prefix(qc_event)
                same_time = not input_time or input_time == event_time_prefix(old_event)
                same_action = correction_action_matches(input_action, old_bare)
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if (
                    topic_ok and same_time and same_action and adjunct_ok
                    and input_quantity and not input_prefix_bare
                    and same_quantity_unit_class(input_quantity, old_quantity)
                ):
                    new_event = quantity_corrected_object_event(topic, old_event, old_adjunct, input_quantity, input_action)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            old_negative_parts = negative_length_quantity_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_negative_parts and topic == qc_topic:
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1050 applied')
