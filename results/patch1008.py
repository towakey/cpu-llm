from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        event = time_word + event_adjunct_from_match(movement) + topic + movement.group("particle") + negative_action
        return topic, event
    return None


INTRANSITIVE_NEGATIVE_TO_POSITIVE = {
'''
new='''        purpose_split = split_purpose_movement_topic(topic) if movement.group("particle") == "に" else None
        if purpose_split:
            object_topic, purpose_stem = purpose_split
            object_topic = canonical_event_topic(object_topic)
            if object_topic is not None:
                event = time_word + event_adjunct_from_match(movement) + object_topic + "を" + purpose_stem + "に" + negative_action
                return object_topic, event
        event = time_word + event_adjunct_from_match(movement) + topic + movement.group("particle") + negative_action
        return topic, event
    return None


INTRANSITIVE_NEGATIVE_TO_POSITIVE = {
'''
assert s.count(old)==1
p.write_text(s.replace(old,new))
print('patched')
