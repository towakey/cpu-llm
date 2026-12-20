from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def duration_quantity_object_event_parts(topic, event):
    if not event or event_is_future(event):
        return None
    parts = object_event_action_parts(topic, event)
    if not parts:
        return None
    quantity, adjunct, bare = split_event_action_quantity(parts[0] + parts[1])
    if not quantity or not TIME_DURATION_QUANTITY_FULL_RE.fullmatch(quantity) or not bare:
        return None
    return parts, quantity, adjunct, bare
'''
new='''def quantity_object_event_parts(topic, event):
    if not event or event_is_future(event):
        return None
    parts = object_event_action_parts(topic, event)
    if not parts:
        return None
    quantity, adjunct, bare = split_event_action_quantity(parts[0] + parts[1])
    if not quantity or not bare:
        return None
    return parts, quantity, adjunct, bare


def duration_quantity_object_event_parts(topic, event):
    parts = quantity_object_event_parts(topic, event)
    if not parts or not TIME_DURATION_QUANTITY_FULL_RE.fullmatch(parts[1]):
        return None
    return parts


def quantity_correction_input_parts(topic, event):
    object_parts = quantity_object_event_parts(topic, event)
    if object_parts:
        return object_parts[1], object_parts[2], object_parts[3]
    parts = intransitive_event_action_parts(topic, event)
    if not parts:
        return None
    quantity, adjunct, prefix_bare = split_event_action_quantity(parts[0])
    if not quantity or prefix_bare:
        return None
    return quantity, adjunct, parts[1]
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    if malformed_leading_quantity_numeral(correction_rest.strip()):
        return None
    return parse_event_write_discourse(correction_rest)
'''
new='''    if malformed_leading_quantity_numeral(correction_rest.strip()):
        return None
    fallback_write = parse_event_write_discourse(correction_rest)
    if fallback_write and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
        target_topic = topic_for_event(DISCOURSE_LAST_EVENT)
        target_parts = negative_duration_quantity_object_event_parts(target_topic, DISCOURSE_LAST_EVENT) if target_topic else None
        input_parts = quantity_correction_input_parts(fallback_write[0], fallback_write[1])
        if target_parts and input_parts and correction_action_matches(input_parts[2], target_parts[3]):
            return None
    return fallback_write
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fallback guard applied')
