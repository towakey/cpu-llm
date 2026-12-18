from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def explicit_event_occurrence_count(topic, event):
    rest = event[len(event_time_prefix(event)):]
    object_prefix = topic + "を"
    if rest.startswith(object_prefix):
        quantity, _adjunct, _bare = split_event_action_quantity(rest[len(object_prefix):])
    else:
        quantity, _adjunct, _bare = split_event_action_quantity(rest)
    return count_quantity_value(quantity)'''
new='''def explicit_event_occurrence_count(topic, event):
    rest = event[len(event_time_prefix(event)):]
    object_prefix = topic + "を"
    if rest.startswith(object_prefix):
        quantity, _adjunct, _bare = split_event_action_quantity(rest[len(object_prefix):])
        return count_quantity_value(quantity)
    movement = movement_event_action_parts(topic, event)
    if movement:
        # movement events carry the count inside the pre-destination prefix (`母と5回計測館に…`)
        # — the plain leading-quantity split only fires when the count leads the whole rest,
        # so an adjunct-first surface silently recorded count 1 and the count query re-rendered
        # the event with its count claim dropped (write-ack lying)
        quantity, _adjunct, _bare = split_event_quantity_prefix(movement[0])
        return count_quantity_value(quantity)
    quantity, _adjunct, _bare = split_event_action_quantity(rest)
    return count_quantity_value(quantity)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1141 applied')
