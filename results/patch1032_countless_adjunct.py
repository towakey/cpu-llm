from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def occurrence_count_event_parts(topic, event):
    if not topic or not event or event_is_negative(event) or event_is_future(event):
        return None
    object_parts = object_event_action_parts(topic, event)
'''
new='''def occurrence_count_event_parts(topic, event):
    if not topic or not event or event_is_negative(event) or event_is_future(event):
        return None

    def occurrence_split(action):
        quantity, adjunct, bare = split_event_action_quantity(action)
        # action stems in this helper can consist solely of an adjunct (`母と` after the
        # verb/topic is removed). split_event_adjunct requires a trailing verb, so recover
        # that terminal adjunct shape here instead of dropping the count-less target
        if not quantity and not adjunct and re.search(r"(?:と一緒に|にて|から|と|で|に|へ|が)$", bare):
            return quantity, bare, ""
        return quantity, adjunct, bare

    object_parts = object_event_action_parts(topic, event)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# only inside occurrence_count_event_parts before objectless_count_parse_result
start=s.index('def occurrence_count_event_parts')
end=s.index('def objectless_count_parse_result',start)
section=s[start:end]
section=section.replace('split_event_action_quantity(object_parts[1])','occurrence_split(object_parts[1])')
section=section.replace('split_event_action_quantity(intransitive_parts[0])','occurrence_split(intransitive_parts[0])')
section=section.replace('split_event_action_quantity(suru_parts[0])','occurrence_split(suru_parts[0])')
section=section.replace('split_event_action_quantity(movement_parts[0])','occurrence_split(movement_parts[0])')
s=s[:start]+section+s[end:]
p.write_text(s)
print('countless adjunct helper patched')
