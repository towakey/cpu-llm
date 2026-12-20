from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
anchor='''def quantity_notation_scope_key(quantity):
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
'''
insert=anchor+'''


def normalize_quantity_notation_text(text):
    def replace(match):
        number_text = match.group(1)
        if not wellformed_count_text(number_text):
            return match.group(0)
        return str(parse_count_text(number_text)) + match.group(0)[len(number_text):]
    return EVENT_QUANTITY_NUMERAL_RE.sub(replace, text or "")


def quantity_movement_query_verb(verb):
    quantity = EVENT_QUANTITY_NUMERAL_RE.match(verb or "")
    if not quantity or not wellformed_count_text(quantity.group(1)):
        return False
    rest = (verb or "")[len(quantity.group(0)):]
    return bool(re.fullmatch(r"[^をはがにへ？\\s、。]{2,}" + MOVEMENT_VERB_FUTURE, rest))
'''
assert s.count(anchor)==1
s=s.replace(anchor,insert,1)
old='''    if re.search(r"(?:何|なに|なんか|どこ|誰|だれ|いつ)|[0-9０-９]|[一二三四五六七八九十]日", match.group("verb")):
        return None
'''
new='''    if re.search(r"(?:何|なに|なんか|どこ|誰|だれ|いつ)|[0-9０-９]|[一二三四五六七八九十]日", match.group("verb")):
        if re.search(r"(?:何|なに|なんか|どこ|誰|だれ|いつ)|[一二三四五六七八九十]日", match.group("verb")) or not quantity_movement_query_verb(match.group("verb")):
            return None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''                            yn_flat = re.sub(r"[をにへがは]", "", event)
                            if yn_object and yn_object not in yn_flat:
                                continue
'''
new='''                            yn_flat = normalize_quantity_notation_text(re.sub(r"[をにへがは]", "", event))
                            if yn_object and normalize_quantity_notation_text(yn_object) not in yn_flat:
                                continue
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''                            yn_stem = yn_verb[:-1]
'''
new='''                            yn_stem = normalize_quantity_notation_text(yn_verb[:-1])
'''
assert s.count(old)==1,s.count(old)
s=s.replace(old,new,1)
p.write_text(s)
print('future quantity query probe patch applied')
