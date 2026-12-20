from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        negative_event = event if new_negative else existing
        positive_event = existing if new_negative else event
        if negative_positive_correction_match(topic, negative_event, positive_event, strict_adjunct=True):
            conflicts.append(existing)
'''
new='''        negative_event = event if new_negative else existing
        positive_event = existing if new_negative else event
        negative_parts = object_event_action_parts(topic, negative_event)
        positive_parts = object_event_action_parts(topic, positive_event)
        if negative_parts and positive_parts:
            teki_positive_forms = teki_negative_core_positive_forms(negative_parts[1])
            if teki_positive_forms and positive_parts[1] not in teki_positive_forms:
                continue
        if negative_positive_correction_match(topic, negative_event, positive_event, strict_adjunct=True):
            conflicts.append(existing)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
