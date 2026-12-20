from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# helper after negative scope matcher
old='''def purpose_movement_action_surface(adjunct, bare):
'''
new='''def negative_length_quantity_event_parts(topic, event):
    if not event or not event_is_negative(event) or event_is_future(event):
        return None
    parts = intransitive_event_action_parts(topic, event)
    if not parts:
        return None
    quantity, adjunct, bare = split_event_action_quantity(parts[0])
    if not quantity or not LENGTH_QUANTITY_FULL_RE.fullmatch(quantity) or bare:
        return None
    return parts, quantity, adjunct


def purpose_movement_action_surface(adjunct, bare):
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# bare quantity correction: allow the same surface replacement for a negative length-quantity target
old='''        if not old_event or event_is_negative(old_event) or len(event_date_counts(old_event)) > 1:
            return None
        duration = bare_duration.group("duration")
        if not duration_replaced_event_text(topic, old_event, duration):
            return None
        return "duration", topic, old_event, duration, target_date
'''
new='''        if not old_event or len(event_date_counts(old_event)) > 1:
            return None
        duration = bare_duration.group("duration")
        if event_is_negative(old_event):
            negative_parts = negative_length_quantity_event_parts(topic, old_event)
            if not negative_parts or not LENGTH_QUANTITY_FULL_RE.fullmatch(duration):
                return None
            new_event = duration_replaced_event_text(topic, old_event, duration)
            if not new_event or new_event == old_event:
                return None
            return "event_rewrite", topic, old_event, new_event, target_date
        if not duration_replaced_event_text(topic, old_event, duration):
            return None
        return "duration", topic, old_event, duration, target_date
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# full-action negative-negative quantity correction before the positive-positive hook
old='''    quantity_correction_write = parse_event_write(raw_rest)
    if quantity_correction_write and not event_is_negative(quantity_correction_write[1]) and not event_is_future(quantity_correction_write[1]):
'''
new='''    negative_quantity_write = parse_event_write(raw_rest)
    negative_input_has_time = bool(re.match(EVENT_TIME_PATTERN, raw_rest))
    if not negative_quantity_write and not negative_input_has_time:
        # correction context inherits the target date; timeless negative writes themselves stay closed
        negative_quantity_write = parse_event_write("昨日" + raw_rest)
    if negative_quantity_write and event_is_negative(negative_quantity_write[1]) and not event_is_future(negative_quantity_write[1]):
        qc_topic, qc_event = negative_quantity_write
        qc_parts = intransitive_event_action_parts(qc_topic, qc_event)
        if qc_parts and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
            topic, old_event, target_date = bare_correction_target()
            old_negative_parts = negative_length_quantity_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_negative_parts and topic == qc_topic:
                old_parts, old_quantity, old_adjunct = old_negative_parts
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                same_action = past_action_surface_match(qc_parts[1], old_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if (
                    same_time and same_action and adjunct_ok
                    and input_quantity and input_quantity != old_quantity
                    and not input_bare
                    and LENGTH_QUANTITY_FULL_RE.fullmatch(input_quantity)
                ):
                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
    quantity_correction_write = parse_event_write(raw_rest)
    if quantity_correction_write and not event_is_negative(quantity_correction_write[1]) and not event_is_future(quantity_correction_write[1]):
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
