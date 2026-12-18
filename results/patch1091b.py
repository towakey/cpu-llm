from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                elif kind == "adjunct_replace":
                    _, topic, event, new_adjunct, _target_date = event_correction
                    prefix = event_time_prefix(event)
                    rest_surface = event[len(prefix):] if prefix else event
                    object_part, action_part = rest_surface.rsplit("を", 1)
                    new_event = prefix + object_part + "を" + new_adjunct + action_part
                    replace_experience_event_surface(topic, event, new_event)'''
new='''                elif kind == "adjunct_replace":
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
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1091b applied')
