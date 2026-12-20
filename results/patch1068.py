from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def length_quantity_scope_key(quantity):
    match = re.fullmatch(r"((?:[0-9０-９]+|[一二三四五六七八九十百千万]+))(キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)", quantity or "")
    if not match:
        return quantity
    unit = {
        "キロメートル": "km", "キロ": "km", "km": "km",
        "センチメートル": "cm", "センチ": "cm", "cm": "cm",
        "ミリメートル": "mm", "mm": "mm",
        "メートル": "m", "m": "m",
    }[match.group(2)]
    number_text = match.group(1)
    number = parse_count_text(number_text)
    if number or number_text.isdigit():
        number_text = str(number)
    return number_text + unit'''
new='''def length_quantity_scope_key(quantity):
    match = re.fullmatch(r"((?:[0-9０-９]+|[一二三四五六七八九十百千万]+))(キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)", quantity or "")
    if not match:
        return quantity
    # canonical micrometers: notation AND unit-family variants of one length (`1m`/`100cm`/
    # `1000mm`) collapse onto one key — equivalent values are the same quantity claim, while
    # distinct values stay distinct. integer arithmetic keeps the conversion exact
    scale = {"km": 1000000000, "m": 1000000, "cm": 10000, "mm": 1000}[
        {
            "キロメートル": "km", "キロ": "km", "km": "km",
            "センチメートル": "cm", "センチ": "cm", "cm": "cm",
            "ミリメートル": "mm", "mm": "mm",
            "メートル": "m", "m": "m",
        }[match.group(2)]
    ]
    number_text = match.group(1)
    number = parse_count_text(number_text)
    if number or number_text.isdigit():
        return str(number * scale) + "len-um"
    return number_text + match.group(2)'''
assert s.count(old)==1
s=s.replace(old,new,1)
old2='''    number_text = match.group(1)
    number = parse_count_text(number_text)
    if number or number_text.isdigit():
        return str(number) + quantity[len(number_text):]
    return quantity'''
new2='''    number_text = match.group(1)
    number = parse_count_text(number_text)
    if number or number_text.isdigit():
        unit = quantity[len(number_text):]
        # canonical tenths-of-a-minute: `1時間`/`60分`/`1時間半`/`90分` collapse onto one key —
        # equivalent durations are the same quantity claim, distinct values stay distinct.
        # `時間半` adds 30 minutes, `分半` 30 seconds; integer arithmetic keeps it exact
        duration_scale = {"時間": 600, "時間半": 600, "分間": 10, "分": 10, "分半": 10}
        if unit in duration_scale:
            tenths = number * duration_scale[unit]
            if unit == "時間半":
                tenths += 300
            elif unit == "分半":
                tenths += 5
            return str(tenths) + "dur-dm"
        return str(number) + unit
    return quantity'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patch1068 applied')
