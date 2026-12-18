from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    if DISCOURSE_WRITE_ADJACENT_EVENT:
        verb_object_write = parse_event_write(raw_rest)
        if verb_object_write and "を" in verb_object_write[1] and not event_is_negative(verb_object_write[1]):
            vo_topic, vo_event = verb_object_write
            adjacent = DISCOURSE_WRITE_ADJACENT_EVENT
            if "を" in adjacent and vo_topic != topic_for_event(adjacent):
                adj_parts = object_event_action_parts(topic_for_event(adjacent) or "", adjacent)
                vo_parts = object_event_action_parts(vo_topic, vo_event)
                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1]:
                    dates = sorted(event_date_counts(adjacent))
                    target_date = dates[-1] if dates else None
                    return "object_replace", topic_for_event(adjacent), adjacent, vo_topic, target_date'''
new='''    if DISCOURSE_WRITE_ADJACENT_EVENT:
        verb_object_write = parse_event_write(raw_rest)
        if verb_object_write and "を" in verb_object_write[1] and not event_is_negative(verb_object_write[1]):
            vo_topic, vo_event = verb_object_write
            adjacent = DISCOURSE_WRITE_ADJACENT_EVENT
            if "を" in adjacent and vo_topic != topic_for_event(adjacent):
                adj_parts = object_event_action_parts(topic_for_event(adjacent) or "", adjacent)
                vo_parts = object_event_action_parts(vo_topic, vo_event)
                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1]:
                    dates = sorted(event_date_counts(adjacent))
                    target_date = dates[-1] if dates else None
                    return "object_replace", topic_for_event(adjacent), adjacent, vo_topic, target_date
            elif "を" in adjacent and vo_topic == topic_for_event(adjacent):
                # adjunct substitution correction (`昨日母に手紙を送った` → `いや、父に手紙を送った`):
                # same object+action but a different adjunct restates the event with the adjunct
                # replaced — falling through to an independent write would leave the corrected
                # memory alive (correction-ack without effect). both adjuncts must be explicit
                # and quantity-free: an empty or quantified side makes the rewrite a meaning
                # change rather than a substitution
                adj_parts = object_event_action_parts(topic_for_event(adjacent) or "", adjacent)
                vo_parts = object_event_action_parts(vo_topic, vo_event)
                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1] and adj_parts[0] != vo_parts[0]:
                    quantity_re = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|本|枚|人)"
                    if adj_parts[0] and vo_parts[0] and not re.search(quantity_re, adj_parts[0]) and not re.search(quantity_re, vo_parts[0]):
                        dates = sorted(event_date_counts(adjacent))
                        target_date = dates[-1] if dates else None
                        return "adjunct_replace", topic_for_event(adjacent), adjacent, vo_parts[0], target_date'''
assert s.count(old)==1
s=s.replace(old,new,1)
# application arm after adjunct_add — reuse same rebuild shape
old2='''                elif kind == "adjunct_add":
                    _, topic, event, insertion, _target_date = event_correction
                    prefix = event_time_prefix(event)
                    rest_surface = event[len(prefix):] if prefix else event
                    object_part, action_part = rest_surface.rsplit("を", 1)
                    new_event = prefix + object_part + "を" + insertion + action_part
                    replace_experience_event_surface(topic, event, new_event)'''
new2='''                elif kind == "adjunct_add":
                    _, topic, event, insertion, _target_date = event_correction
                    prefix = event_time_prefix(event)
                    rest_surface = event[len(prefix):] if prefix else event
                    object_part, action_part = rest_surface.rsplit("を", 1)
                    new_event = prefix + object_part + "を" + insertion + action_part
                    replace_experience_event_surface(topic, event, new_event)
                elif kind == "adjunct_replace":
                    _, topic, event, new_adjunct, _target_date = event_correction
                    prefix = event_time_prefix(event)
                    rest_surface = event[len(prefix):] if prefix else event
                    object_part, action_part = rest_surface.rsplit("を", 1)
                    new_event = prefix + object_part + "を" + new_adjunct + action_part
                    replace_experience_event_surface(topic, event, new_event)'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patch1091 applied')
