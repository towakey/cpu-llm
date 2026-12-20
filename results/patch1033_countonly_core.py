from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''EVENT_COUNT_NUMBER_CORE = r"(?:[0-9]+|[一二三四五六七八九十百千万]+)"
EVENT_NUMERIC_QUANTITY_CORE = EVENT_COUNT_NUMBER_CORE + r"(?:人前|時間半|時間|分間|分半|回|杯|分|キロメートル|センチメートル|ミリメートル|メートル|キログラム|グラム|ミリリットル|リットル|パック|個|本|冊|枚|丁|袋|曲|つ|種類|キロ|センチ|km|cm|mm|kg|g|ml|cc|L|m)"
'''
new='''EVENT_COUNT_NUMBER_CORE = r"(?:[0-9]+|[一二三四五六七八九十百千万]+)"
EVENT_NUMERIC_QUANTITY_CORE = r"(?:" + EVENT_COUNT_NUMBER_CORE + r"回|(?:[0-9]+|[一二三四五六七八九十])(?:人前|時間半|時間|分間|分半|杯|分|キロメートル|センチメートル|ミリメートル|メートル|キログラム|グラム|ミリリットル|リットル|パック|個|本|冊|枚|丁|袋|曲|つ|種類|キロ|センチ|km|cm|mm|kg|g|ml|cc|L|m))"
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('count-only core patched')
