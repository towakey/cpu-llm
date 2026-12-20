from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def negative_length_quantity_event_parts(topic, event):
    if not event or not event_is_negative(event) or event_is_future(event):
        return None
    parts = intransitive_event_action_parts(topic, event)
    if not parts:
        return None
    quantity, adjunct, bare = split_event_action_quantity(parts[0])
    if not quantity or not LENGTH_QUANTITY_FULL_RE.fullmatch(quantity) or bare:
        return None
    return parts, quantity, adjunct
'''
new='''def length_quantity_intransitive_event_parts(topic, event):
    if not event or event_is_future(event):
        return None
    parts = intransitive_event_action_parts(topic, event)
    if not parts:
        return None
    quantity, adjunct, bare = split_event_action_quantity(parts[0])
    if not quantity or not LENGTH_QUANTITY_FULL_RE.fullmatch(quantity) or bare:
        return None
    return parts, quantity, adjunct


def negative_length_quantity_event_parts(topic, event):
    parts = length_quantity_intransitive_event_parts(topic, event)
    return parts if parts and event_is_negative(event) else None


def positive_length_quantity_event_parts(topic, event):
    parts = length_quantity_intransitive_event_parts(topic, event)
    return parts if parts and not event_is_negative(event) else None


def quantity_corrected_intransitive_event(old_event, old_adjunct, input_quantity, input_action):
    return event_time_prefix(old_event) + old_adjunct + input_quantity + input_action
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# extend negative-input block with a positive-target cross-polarity correction branch
old='''            if old_negative_parts and topic == qc_topic:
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
'''
new='''            if old_negative_parts and topic == qc_topic:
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
            old_positive_parts = positive_length_quantity_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_positive_parts and topic == qc_topic:
                old_parts, _old_quantity, old_adjunct = old_positive_parts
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
                    new_event = quantity_corrected_intransitive_event(old_event, old_adjunct, input_quantity, qc_parts[1])
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# positive input + negative target: explicit correction may change polarity and quantity together
old='''            if old_parts and topic == qc_topic:
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_parts[0])
                old_quantity, old_adjunct, old_bare = split_event_action_quantity(old_parts[0])
'''
new='''            old_negative_parts = negative_length_quantity_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_negative_parts and topic == qc_topic:
                old_parts, _old_quantity, old_adjunct = old_negative_parts
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not input_time or input_time == event_time_prefix(old_event)
                same_action = correction_action_matches(qc_parts[1], old_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if (
                    same_time and same_action and adjunct_ok
                    and input_quantity and not input_bare
                    and LENGTH_QUANTITY_FULL_RE.fullmatch(input_quantity)
                ):
                    new_event = quantity_corrected_intransitive_event(old_event, old_adjunct, input_quantity, qc_parts[1])
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            if old_parts and topic == qc_topic:
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_parts[0])
                old_quantity, old_adjunct, old_bare = split_event_action_quantity(old_parts[0])
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('polarity correction patched')
