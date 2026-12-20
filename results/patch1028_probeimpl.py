from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
anchor='''def objectless_count_parse_result(match, reduction=False, intransitive=False):
'''
helpers='''def occurrence_count_event_parts(topic, event):
    if not topic or not event or event_is_negative(event) or event_is_future(event):
        return None
    object_parts = object_event_action_parts(topic, event)
    if object_parts:
        quantity, action_adjunct, action = split_event_action_quantity(object_parts[1])
        if action_adjunct or not action or (quantity and count_quantity_value(quantity) is None):
            return None
        count = count_quantity_value(quantity) or 1
        return "object", count, bool(quantity), object_parts[0], action, ""
    intransitive_parts = intransitive_event_action_parts(topic, event)
    if intransitive_parts:
        quantity, adjunct, bare_prefix = split_event_action_quantity(intransitive_parts[0])
        if bare_prefix or (quantity and count_quantity_value(quantity) is None):
            return None
        count = count_quantity_value(quantity) or 1
        return "intransitive", count, bool(quantity), adjunct, intransitive_parts[1], ""
    suru_parts = suru_event_action_parts(topic, event)
    if suru_parts:
        quantity, adjunct, bare_prefix = split_event_action_quantity(suru_parts[0])
        if bare_prefix or (quantity and count_quantity_value(quantity) is None):
            return None
        count = count_quantity_value(quantity) or 1
        return "suru", count, bool(quantity), adjunct, suru_parts[1], ""
    movement_parts = movement_event_action_parts(topic, event)
    if movement_parts:
        quantity, adjunct, bare_prefix = split_event_action_quantity(movement_parts[0])
        particle_action = movement_parts[1]
        particle = "から" if particle_action.startswith("から") else particle_action[:1]
        action = particle_action[len(particle):]
        if bare_prefix or not action or (quantity and count_quantity_value(quantity) is None):
            return None
        count = count_quantity_value(quantity) or 1
        return "movement", count, bool(quantity), adjunct, action, particle
    return None


'''
assert s.count(anchor)==1
s=s.replace(anchor,helpers+anchor,1)
old='''    count_reduction = EVENT_COUNT_REDUCTION_RE.fullmatch(rest)
    if count_reduction:
        old_event = correction_candidates(
            count_reduction.group("topic"), count_reduction.group("time") or "", correction_input_action(count_reduction), event_adjunct_from_match(count_reduction), group_semantic=True
        )
        if not old_event:
            return None
        target_date = time_target_date(count_reduction.group("time") or "") if count_reduction.group("time") else None
        base_count = semantic_past_event_group_count(count_reduction.group("topic"), old_event, target_date)
        reduced_count = max(base_count - parse_count_text(count_reduction.group("count")), 0)
        return "count", count_reduction.group("topic"), old_event, reduced_count, target_date
    # object-quantity count correction (`いや、2本だった`/`いや、2本買った` after
'''
new='''    count_reduction = EVENT_COUNT_REDUCTION_RE.fullmatch(rest)
    if count_reduction:
        old_event = correction_candidates(
            count_reduction.group("topic"), count_reduction.group("time") or "", correction_input_action(count_reduction), event_adjunct_from_match(count_reduction), group_semantic=True
        )
        if not old_event:
            return None
        target_date = time_target_date(count_reduction.group("time") or "") if count_reduction.group("time") else None
        base_count = semantic_past_event_group_count(count_reduction.group("topic"), old_event, target_date)
        reduced_count = max(base_count - parse_count_text(count_reduction.group("count")), 0)
        return "count", count_reduction.group("topic"), old_event, reduced_count, target_date
    full_count_write = parse_event_write(raw_rest)
    if full_count_write and not event_is_negative(full_count_write[1]) and not event_is_future(full_count_write[1]) and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
        fc_topic, fc_event = full_count_write
        input_count_parts = occurrence_count_event_parts(fc_topic, fc_event)
        topic, old_event, target_date = bare_correction_target()
        target_count_parts = occurrence_count_event_parts(topic, old_event) if topic and old_event and len(event_date_counts(old_event)) <= 1 else None
        if input_count_parts and input_count_parts[2] and target_count_parts:
            input_kind, input_count, _input_had_count, input_adjunct, input_action, _input_particle = input_count_parts
            target_kind, _target_count, _target_had_count, target_adjunct, target_action, target_particle = target_count_parts
            input_time = event_time_prefix(fc_event)
            same_time = not input_time or input_time == event_time_prefix(old_event)
            same_action = past_action_surface_match(input_action, target_action)
            if input_kind == "object":
                topic_ok = fc_topic == topic
            elif target_kind in ("intransitive", "suru") and input_kind == target_kind:
                topic_ok = fc_topic == topic
            else:
                topic_ok = True
            if target_kind == "movement":
                destination_adjunct = topic + target_particle
                adjunct_ok = not input_adjunct or input_adjunct in (target_adjunct, destination_adjunct)
            else:
                adjunct_ok = not input_adjunct or input_adjunct == target_adjunct
            if topic_ok and same_time and same_action and adjunct_ok:
                return "count", topic, old_event, input_count, target_date
    # object-quantity count correction (`いや、2本だった`/`いや、2本買った` after
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('count correction patched')
