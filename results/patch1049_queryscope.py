from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def negative_prefix_quantity_scope_match(query_parts, event_parts):
    # a length/duration-quantity negative is narrow: `25メートル泳がなかった` does not deny
    # bare/50m swimming. degree/frequency words are not quantity scope here — they keep the existing
    # adjunct-echo leniency (`とても疲れて見なかった` answers the bare negative query)
    event_quantity = split_event_action_quantity(event_parts[0])[0]
    if not event_quantity or not (LENGTH_QUANTITY_FULL_RE.fullmatch(event_quantity) or TIME_DURATION_QUANTITY_FULL_RE.fullmatch(event_quantity)):
        return True
    query_quantity = split_event_action_quantity(query_parts[0])[0]
    return bool(query_quantity) and quantity_notation_scope_key(query_quantity) == quantity_notation_scope_key(event_quantity)
'''
new='''def negative_prefix_quantity_scope_match(query_parts, event_parts):
    # a length/duration-quantity negative is narrow: `25メートル泳がなかった` does not deny
    # bare/50m swimming. degree/frequency words are not quantity scope here — they keep the existing
    # adjunct-echo leniency (`とても疲れて見なかった` answers the bare negative query)
    event_quantity = split_event_action_quantity(event_parts[0])[0] or split_event_action_quantity(event_parts[1])[0]
    if not event_quantity or not (LENGTH_QUANTITY_FULL_RE.fullmatch(event_quantity) or TIME_DURATION_QUANTITY_FULL_RE.fullmatch(event_quantity)):
        return True
    query_quantity = split_event_action_quantity(query_parts[0])[0] or split_event_action_quantity(query_parts[1])[0]
    return bool(query_quantity) and quantity_notation_scope_key(query_quantity) == quantity_notation_scope_key(event_quantity)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        return past_action_surface_match(event_parts[1], query_parts[1])
'''
new='''        return past_action_surface_match(normalize_quantity_notation_text(event_parts[1]), normalize_quantity_notation_text(query_parts[1]))
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched query scope')
