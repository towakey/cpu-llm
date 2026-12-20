from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    if match.groupdict().get("quantity") or split_event_action_quantity(action)[0]:
        return None
    topic = canonical_event_topic(match.group("topic"))
    if topic is None:
        return None
    event = time_word + clock_only_place(match) + topic + "を" + event_adjunct_from_match(match, skip_clock_place=True) + action
'''
new='''    lead_quantity = match.groupdict().get("quantity") or ""
    action_quantity = split_event_action_quantity(action)[0]
    if match.groupdict().get("quantity_no") or (lead_quantity and action_quantity):
        return None
    quantity = lead_quantity or action_quantity
    if quantity and not wellformed_full_quantity(quantity, TIME_DURATION_QUANTITY_FULL_RE):
        return None
    topic = canonical_event_topic(match.group("topic"))
    if topic is None:
        return None
    event = time_word + clock_only_place(match) + topic + "を" + event_adjunct_from_match(match, skip_clock_place=True) + lead_quantity + action
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    + r"(?:(?P<quantity>" + EVENT_QUANTITY_CORE + r")(?:の)?)?(?P<topic>[^をは？\s、。]{1,15})(?:を|は)(?P<action>[^。？]{1,30}(?:ませんでした|ません|なかった))(?:よね|よ|ね|の)?。?$"
'''
new='''    + r"(?:(?P<quantity>" + EVENT_QUANTITY_CORE + r")(?P<quantity_no>の)?)?(?P<topic>[^をは？\s、。]{1,15})(?:を|は)(?P<action>[^。？]{1,30}(?:ませんでした|ません|なかった))(?:よね|よ|ね|の)?。?$"
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        quantity_negative = parse_negative_movement_write(normalized) or parse_negative_intransitive_write(normalized)
        if quantity_negative:
            quantity_parts = movement_event_action_parts(quantity_negative[0], quantity_negative[1]) or intransitive_event_action_parts(quantity_negative[0], quantity_negative[1])
            negative_quantity = split_event_action_quantity(quantity_parts[0] if quantity_parts else "")[0]
'''
new='''        quantity_negative = parse_negative_movement_write(normalized) or parse_negative_intransitive_write(normalized) or parse_negative_object_event_write(normalized)
        if quantity_negative:
            quantity_parts = movement_event_action_parts(quantity_negative[0], quantity_negative[1]) or intransitive_event_action_parts(quantity_negative[0], quantity_negative[1]) or object_event_action_parts(quantity_negative[0], quantity_negative[1])
            negative_quantity = split_event_action_quantity(quantity_parts[0] if quantity_parts else "")[0] or split_event_action_quantity(quantity_parts[1] if quantity_parts else "")[0]
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
