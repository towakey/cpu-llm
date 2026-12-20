from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def negative_duration_quantity_suru_event_parts(topic, event):
'''
new='''def positive_duration_quantity_suru_event_parts(topic, event):
    if not event or event_is_future(event) or event_is_negative(event):
        return None
    parts = suru_event_action_parts(topic, event)
    if not parts:
        return None
    quantity, adjunct, bare = split_event_action_quantity(parts[0])
    if not quantity or not TIME_DURATION_QUANTITY_FULL_RE.fullmatch(quantity) or bare:
        return None
    return parts, quantity, adjunct


def negative_duration_quantity_suru_event_parts(topic, event):
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old2='''                if (
                    same_time and same_action and adjunct_ok
                    and input_quantity and not input_bare
                    and same_quantity_unit_class(input_quantity, old_quantity)
                ):
                    new_event = quantity_corrected_intransitive_event(old_event, old_adjunct, input_quantity, qc_parts[1])
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
    quantity_correction_write = parse_event_write(raw_rest)
'''
new2='''                if (
                    same_time and same_action and adjunct_ok
                    and input_quantity and not input_bare
                    and same_quantity_unit_class(input_quantity, old_quantity)
                ):
                    new_event = quantity_corrected_intransitive_event(old_event, old_adjunct, input_quantity, qc_parts[1])
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            old_positive_suru_parts = positive_duration_quantity_suru_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
            if old_positive_suru_parts and qc_suru_parts and topic == qc_topic:
                old_parts, old_quantity, old_adjunct = old_positive_suru_parts
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_suru_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not negative_input_has_time or input_time == event_time_prefix(old_event)
                same_action = past_action_surface_match(qc_suru_parts[1], old_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if (
                    same_time and same_action and adjunct_ok
                    and input_quantity and input_quantity != old_quantity
                    and not input_bare
                    and TIME_DURATION_QUANTITY_FULL_RE.fullmatch(input_quantity)
                ):
                    # suru shape mirrors the movement constructor: time+adjunct+quantity+topic+action
                    new_event = quantity_corrected_movement_event(old_event, old_adjunct, input_quantity, topic, qc_suru_parts[1])
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
    quantity_correction_write = parse_event_write(raw_rest)
'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patch1061 applied')
