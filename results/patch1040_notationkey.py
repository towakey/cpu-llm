from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def length_quantity_scope_key(quantity):
'''
new='''def quantity_notation_scope_key(quantity):
    length_key = length_quantity_scope_key(quantity)
    if length_key != quantity:
        return length_key
    match = EVENT_QUANTITY_NUMERAL_RE.fullmatch(quantity or "")
    if not match:
        return quantity
    number_text = match.group(1)
    number = parse_count_text(number_text)
    if number or number_text.isdigit():
        return str(number) + quantity[len(number_text):]
    return quantity


def length_quantity_scope_key(quantity):
'''
# length_quantity_scope_key is defined later; insert before it but it calls it at runtime only
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        if query_is_count and not event_is_count:
            pass
        else:
            return False
'''
new='''        if query_is_count and not event_is_count:
            pass
        elif quantity_notation_scope_key(query_quantity) == quantity_notation_scope_key(event_quantity):
            pass
        else:
            return False
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('quantity notation key added')
