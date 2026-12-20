from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='DURATION_QUANTITY_FULL_RE = re.compile(r"(?:(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)|(?:[0-9]+|[一二三四五六七八九十])(?:時間半|時間|分間|分半|分|杯|個|枚|本|冊|匹|口))$")'
new='DURATION_QUANTITY_FULL_RE = re.compile(r"(?:(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m|時間半|時間|分間|分半|分|杯|個|枚|本|冊|匹|口))$")'
assert s.count(old)==1
s=s.replace(old,new,1)
old='ACTION_QUANTITY_CORRECTION_FULL_RE = re.compile(r"(?:(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)|(?:[0-9]+|[一二三四五六七八九十])(?:時間半|時間|分間|分半|分))$")'
new='ACTION_QUANTITY_CORRECTION_FULL_RE = re.compile(r"(?:(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m|時間半|時間|分間|分半|分))$")'
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('duration/action correction regex widened')
