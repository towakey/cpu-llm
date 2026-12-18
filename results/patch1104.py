from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# adjunct_replace: the primary fix with explanation
old='''                elif kind == "adjunct_replace":
                    new_time = event_correction[5] if len(event_correction) > 5 else ""
                    _, topic, event, new_adjunct, _target_date = event_correction[:5]
                    prefix = event_time_prefix(event)
                    rest_surface = event[len(prefix):] if prefix else event
                    object_part, action_part = rest_surface.rsplit("を", 1)'''
new='''                elif kind == "adjunct_replace":
                    new_time = event_correction[5] if len(event_correction) > 5 else ""
                    _, topic, event, new_adjunct, _target_date = event_correction[:5]
                    prefix = event_time_prefix(event)
                    rest_surface = event[len(prefix):] if prefix else event
                    # split at the FIRST を: chains carry multiple object clauses
                    # (`映画を母と見て本を読んだ`) and rsplit split at the last clause — injecting
                    # the replacement adjunct into the second clause (`本を父と読んだ`) — a
                    # semantic corruption of the correction. actions never contain を, so
                    # single-clause surfaces split identically either way
                    object_part, action_part = rest_surface.split("を", 1)'''
assert s.count(old)==1
s=s.replace(old,new,1)
# object_replace and adjunct_add: same first-を reasoning, one-line change each
old2='''                    _object_part, action_part = rest_surface.rsplit("を", 1)
                    new_event = prefix + new_object + "を" + action_part'''
new2='''                    _object_part, action_part = rest_surface.split("を", 1)
                    new_event = prefix + new_object + "を" + action_part'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
old3='''                    object_part, action_part = rest_surface.rsplit("を", 1)
                    new_event = prefix + object_part + "を" + insertion + action_part'''
new3='''                    object_part, action_part = rest_surface.split("を", 1)
                    new_event = prefix + object_part + "を" + insertion + action_part'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('patch1104 applied x3')
