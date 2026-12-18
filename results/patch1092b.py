from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                    # a correction input carrying its own time prefix (`いや、おととい父に…`)
                    # restates the date too; the rewrite keeps the adjacent event's time, so
                    # applying it would silently drop the time correction — skip conservatively
                    if adj_parts[0] and vo_parts[0] and not event_time_prefix(vo_event) and not re.search(quantity_re, adj_parts[0]) and not re.search(quantity_re, vo_parts[0]):
                        dates = sorted(event_date_counts(adjacent))
                        target_date = dates[-1] if dates else None
                        return "adjunct_replace", topic_for_event(adjacent), adjacent, vo_parts[0], target_date'''
new='''                    if adj_parts[0] and vo_parts[0] and not re.search(quantity_re, adj_parts[0]) and not re.search(quantity_re, vo_parts[0]):
                        dates = sorted(event_date_counts(adjacent))
                        target_date = dates[-1] if dates else None
                        # a correction input carrying its own time prefix (`いや、おととい父に…`)
                        # restates the date too — the rewrite honors it and rebuilds the date
                        # metadata exactly like a redate correction
                        return "adjunct_replace", topic_for_event(adjacent), adjacent, vo_parts[0], target_date, event_time_prefix(vo_event)'''
assert s.count(old)==1
s=s.replace(old,new,1)
old2='''                elif kind == "adjunct_replace":
                    _, topic, event, new_adjunct, _target_date = event_correction
                    prefix = event_time_prefix(event)
                    rest_surface = event[len(prefix):] if prefix else event
                    object_part, action_part = rest_surface.rsplit("を", 1)
                    old_parts = object_event_action_parts(topic, event)
                    # the canonical surface carries the old adjunct as a prefix of the action
                    # segment; it must be stripped or the rewrite concatenates both adjuncts
                    if old_parts and old_parts[0] and action_part.startswith(old_parts[0]):
                        action_part = action_part[len(old_parts[0]):]
                    new_event = prefix + object_part + "を" + new_adjunct + action_part
                    replace_experience_event_surface(topic, event, new_event)'''
new2='''                elif kind == "adjunct_replace":
                    new_time = event_correction[5] if len(event_correction) > 5 else ""
                    _, topic, event, new_adjunct, _target_date = event_correction[:5]
                    prefix = event_time_prefix(event)
                    rest_surface = event[len(prefix):] if prefix else event
                    object_part, action_part = rest_surface.rsplit("を", 1)
                    old_parts = object_event_action_parts(topic, event)
                    # the canonical surface carries the old adjunct as a prefix of the action
                    # segment; it must be stripped or the rewrite concatenates both adjuncts
                    if old_parts and old_parts[0] and action_part.startswith(old_parts[0]):
                        action_part = action_part[len(old_parts[0]):]
                    new_event = (new_time or prefix) + object_part + "を" + new_adjunct + action_part
                    total = sum(event_date_counts(event).values()) or 1
                    old_dates = stored_event_dates(event)
                    if replace_experience_event_surface(topic, event, new_event) and new_time:
                        was_future = bool(old_dates) and all(d >= current_date().isoformat() for d in old_dates)
                        new_dates = weekend_range_dates(new_time)
                        if not new_dates:
                            fallback_date = time_target_date(new_time, future=True) if was_future else time_target_date(new_time)
                            new_dates = {fallback_date} if fallback_date else set()
                        experience_index.setdefault(EVENT_DATE_KEY, {})[new_event] = {d: total for d in new_dates}
                        save_experience_index(experience_index)'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patch1092b applied')
