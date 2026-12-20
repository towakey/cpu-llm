from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''EVENT_NUMERIC_QUANTITY_CORE = r"(?:[0-9]+|[一二三四五六七八九十])(?:人前|時間半|時間|分間|分半|回|杯|分|キロメートル|センチメートル|ミリメートル|メートル|キログラム|グラム|ミリリットル|リットル|パック|個|本|冊|枚|丁|袋|曲|つ|種類|キロ|センチ|km|cm|mm|kg|g|ml|cc|L|m)"
'''
new='''EVENT_COUNT_NUMBER_CORE = r"(?:[0-9]+|[一二三四五六七八九十百千万]+)"
EVENT_NUMERIC_QUANTITY_CORE = EVENT_COUNT_NUMBER_CORE + r"(?:人前|時間半|時間|分間|分半|回|杯|分|キロメートル|センチメートル|ミリメートル|メートル|キログラム|グラム|ミリリットル|リットル|パック|個|本|冊|枚|丁|袋|曲|つ|種類|キロ|センチ|km|cm|mm|kg|g|ml|cc|L|m)"
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''def parse_count_text(count_text):
    return int(count_text) if count_text.isdigit() else COUNT_WORDS.get(count_text, 0)
'''
new='''def parse_count_text(count_text):
    if count_text.isdigit():
        return int(count_text)
    if count_text in COUNT_WORDS:
        return COUNT_WORDS[count_text]
    if not count_text or not re.fullmatch(r"[一二三四五六七八九十百千万]+", count_text):
        return 0
    total = 0
    section = 0
    digit = 0
    small_units = {"十": 10, "百": 100, "千": 1000}
    for char in count_text:
        if char in COUNT_WORDS and char != "十":
            digit = COUNT_WORDS[char]
        elif char in small_units:
            section += (digit or 1) * small_units[char]
            digit = 0
        elif char == "万":
            section += digit
            total += (section or 1) * 10000
            section = digit = 0
        else:
            return 0
    return total + section + digit
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''            if re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十])回", drop_count) and drop_wo.group("action") in ("確認した", "確認しました", "予約した", "予約しました", "やった", "やりました"):
'''
new='''            if re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)回", drop_count) and drop_wo.group("action") in ("確認した", "確認しました", "予約した", "予約しました", "やった", "やりました"):
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('impl patched')
