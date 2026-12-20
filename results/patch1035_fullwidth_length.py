from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
repls=[
('(?:[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)','(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)'),
('((?:[0-9]+|[一二三四五六七八九十百千万]+))(キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)','((?:[0-9０-９]+|[一二三四五六七八九十百千万]+))(キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)'),
('LENGTH_QUANTITY_FULL_RE = re.compile(r"(?:[0-9]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)")','LENGTH_QUANTITY_FULL_RE = re.compile(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)")'),
('([0-9]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)','([0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)'),
]
for old,new in repls:
 assert old in s,old
 s=s.replace(old,new)
for token in ['(?P<duration>(?:[0-9]+|[一二三四五六七八九十百千万]+)(?:時間半','DURATION_QUANTITY_FULL_RE = re.compile(r"(?:[0-9]+|[一二三四五六七八九十百千万]+)(?:時間半','ACTION_QUANTITY_CORRECTION_FULL_RE = re.compile(r"(?:[0-9]+|[一二三四五六七八九十百千万]+)(?:時間半']:
 assert token in s,token
 s=s.replace(token,token.replace('[0-9]+|','[0-9０-９]+|'),1)
p.write_text(s)
print('fullwidth length patched')
