from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def length_quantity_scope_key(quantity):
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


LENGTH_QUANTITY_FULL_RE = re.compile(r"(?:[0-9]+|[一二三四五六七八九十])(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)")
'''
new='''def length_quantity_scope_key(quantity):
    match = re.fullmatch(r"((?:[0-9]+|[一二三四五六七八九十百千万]+))(キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)", quantity or "")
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
    return number_text + unit


LENGTH_QUANTITY_FULL_RE = re.compile(r"(?:[0-9]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)")
'''
assert s.count(old)==1
s=s.replace(old,new,1)
for old in [
'''    r"^(?P<duration>(?:[0-9]+|[一二三四五六七八九十])(?:時間半|時間|分間|分半|分|キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m|杯|個|枚|本|冊|匹|口))(?:だけ|のみ|だった|でした|です|だ)(?:です|だ)?。?$"
''',
'''DURATION_QUANTITY_FULL_RE = re.compile(r"(?:[0-9]+|[一二三四五六七八九十])(?:時間半|時間|分間|分半|分|キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m|杯|個|枚|本|冊|匹|口)$")
''',
'''ACTION_QUANTITY_CORRECTION_FULL_RE = re.compile(r"(?:[0-9]+|[一二三四五六七八九十])(?:時間半|時間|分間|分半|分|キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)$")
'''
]:
    assert s.count(old)==1,old[:60]
    s=s.replace(old,old.replace('[0-9]+|[一二三四五六七八九十]','[0-9]+|[一二三四五六七八九十百千万]+'),1)
p.write_text(s)
print('length regexes patched')
