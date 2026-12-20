from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# notation-only length unit keys: no conversion across magnitude families
old='''def purpose_movement_action_surface(adjunct, bare):
'''
new='''def length_quantity_scope_key(quantity):
    match = re.fullmatch(r"((?:[0-9]+|[一二三四五六七八九十]))(キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)", quantity or "")
    if not match:
        return quantity
    unit = {
        "キロメートル": "km", "キロ": "km", "km": "km",
        "センチメートル": "cm", "センチ": "cm", "cm": "cm",
        "ミリメートル": "mm", "mm": "mm",
        "メートル": "m", "m": "m",
    }[match.group(2)]
    return match.group(1) + unit


def negative_prefix_quantity_scope_match(query_parts, event_parts):
    # a quantity negative is narrow: `25メートル泳がなかった` does not deny bare/50m swimming.
    # plain negative events remain broad and can contradict any positive quantity query
    event_quantity = split_event_action_quantity(event_parts[0])[0]
    if not event_quantity:
        return True
    query_quantity = split_event_action_quantity(query_parts[0])[0]
    return bool(query_quantity) and length_quantity_scope_key(query_quantity) == length_quantity_scope_key(event_quantity)


def purpose_movement_action_surface(adjunct, bare):
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# positive-query negative-evidence branch
old='''    if event_is_negative(event):
        # general object te-ki negatives are exact compound claims, not plain core negation.
'''
new='''    if event_is_negative(event):
        if not negative_prefix_quantity_scope_match(query_parts, event_parts):
            return False
        # general object te-ki negatives are exact compound claims, not plain core negation.
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# negative-query exact branch
old='''    if negative_event:
        return past_action_surface_match(event_parts[1], query_parts[1])
    return negative_positive_correction_match(topic, query_event, event, allow_progressive=allow_progressive)
'''
new='''    if negative_event:
        if not negative_prefix_quantity_scope_match(query_parts, event_parts):
            return False
        return past_action_surface_match(event_parts[1], query_parts[1])
    return negative_positive_correction_match(topic, query_event, event, allow_progressive=allow_progressive)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('scope patched')
