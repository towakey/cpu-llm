from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
anchor='''def quantity_movement_query_verb(verb):
    quantity = EVENT_QUANTITY_NUMERAL_RE.match(verb or "")
    if not quantity or not wellformed_count_text(quantity.group(1)):
        return False
    rest = (verb or "")[len(quantity.group(0)):]
    return bool(re.fullmatch(r"[^をはがにへ？\\s、。]{2,}" + MOVEMENT_VERB_FUTURE, rest))
'''
insert=anchor+'''


def movement_quantity_before_topic(topic, event):
    rest = event[len(event_time_prefix(event)):]
    for particle in ("に", "へ"):
        marker = topic + particle
        if marker not in rest:
            continue
        prefix = rest.split(marker, 1)[0]
        for quantity in EVENT_QUANTITY_NUMERAL_RE.finditer(prefix):
            if quantity.end() == len(prefix) and wellformed_count_text(quantity.group(1)):
                return quantity.group(0)
    return ""
'''
assert s.count(anchor)==1
s=s.replace(anchor,insert,1)
old='''                                    composite_action = event_topic + object_action if event_topic and object_action else None
                                    if object_action not in accepted_surfaces and composite_action not in accepted_surfaces:
                                        continue
'''
new='''                                    composite_action = event_topic + object_action if event_topic and object_action else None
                                    quantity_composite_action = None
                                    if event_topic and object_action:
                                        topic_quantity = movement_quantity_before_topic(event_topic, event)
                                        if topic_quantity:
                                            quantity_composite_action = topic_quantity + composite_action
                                    accepted_keys = tuple(normalize_quantity_notation_text(surface) for surface in accepted_surfaces)
                                    if (
                                        normalize_quantity_notation_text(object_action) not in accepted_keys
                                        and normalize_quantity_notation_text(composite_action) not in accepted_keys
                                        and normalize_quantity_notation_text(quantity_composite_action) not in accepted_keys
                                    ):
                                        continue
'''
assert s.count(old)==1,s.count(old)
s=s.replace(old,new,1)
p.write_text(s)
print('movement quantity future composite probe patch applied')
