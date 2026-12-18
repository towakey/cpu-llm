from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    negative_object = object_event_action_parts(topic, negative_event)
    if negative_object:'''
new='''    negative_object = object_event_action_parts(topic, negative_event)
    if not negative_object and inverse_positive:
        # chain/subordinate negative surfaces (`走りながら音楽を聞かなかった`): the nagara
        # prefix breaks the object-frame parse, so a positive inverse correction never
        # retracted the negative memory — both the retraction and the new positive write
        # survived in contradiction (correction-ack without effect). the object clause is
        # contiguous inside the surface — fragment-match it with the same leniency envelope
        # as the cancellation pairing (#1114)
        positive_input_parts = object_event_action_parts(topic, positive_event)
        inverse_negative_rest = negative_event[len(event_time_prefix(negative_event)):]
        if positive_input_parts and positive_input_parts[1] and "を" in inverse_negative_rest:
            inverse_fragment = re.search(re.escape(topic) + r"を([^を、。]{1,15})", inverse_negative_rest)
            if inverse_fragment and correction_action_matches(positive_input_parts[1], inverse_fragment.group(1)):
                return True
    if negative_object:'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1117 applied')
