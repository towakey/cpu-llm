from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def malformed_quantity_numeral(quantity):
    number = re.match(EVENT_COUNT_NUMBER_CORE, quantity or "")
    return bool(number and not wellformed_count_text(number.group(0)))


'''
new='''EVENT_QUANTITY_UNITS_CORE = r"(?:回|度|人前|時間半|時間|分間|分半|杯|分|キロメートル|センチメートル|ミリメートル|メートル|キログラム|グラム|ミリリットル|リットル|パック|個|本|冊|枚|丁|袋|曲|つ|種類|キロ|センチ|km|cm|mm|kg|g|ml|cc|L|m)"
EVENT_QUANTITY_NUMERAL_RE = re.compile(r"(" + EVENT_COUNT_NUMBER_CORE + r")" + EVENT_QUANTITY_UNITS_CORE)


def malformed_quantity_numeral(quantity):
    number = re.match(EVENT_COUNT_NUMBER_CORE, quantity or "")
    return bool(number and not wellformed_count_text(number.group(0)))


def malformed_leading_quantity_numeral(text):
    match = EVENT_QUANTITY_NUMERAL_RE.match(text or "")
    return bool(match and not wellformed_count_text(match.group(1)))


'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    for match in re.finditer(r"([0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|度|人前|時間半|時間|分間|分半|杯|分|キロメートル|センチメートル|ミリメートル|メートル|キログラム|グラム|ミリリットル|リットル|パック|個|本|冊|枚|丁|袋|曲|つ|種類|キロ|センチ|km|cm|mm|kg|g|ml|cc|L|m)", event):
'''
new='''    for match in EVENT_QUANTITY_NUMERAL_RE.finditer(event):
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    if re.search(r"(?:なかった|てない|ていない|でない|でいない|ないんだ)(?:の)?。?$", correction_rest.strip()):
        return None
    return parse_event_write_discourse(correction_rest)
'''
new='''    if re.search(r"(?:なかった|てない|ていない|でない|でいない|ないんだ)(?:の)?。?$", correction_rest.strip()):
        return None
    if malformed_leading_quantity_numeral(correction_rest.strip()):
        return None
    return parse_event_write_discourse(correction_rest)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('leading malformed correction guard added')
