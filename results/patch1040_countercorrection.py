from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    r"^(?P<duration>(?:(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)|(?:[0-9]+|[一二三四五六七八九十])(?:時間半|時間|分間|分半|分|杯|個|枚|本|冊|匹|口)))(?:だけ|のみ|だった|でした|です|だ)(?:です|だ)?。?$"
'''
new='''    r"^(?P<duration>(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m|時間半|時間|分間|分半|分|杯|個|枚|本|冊|匹|口))(?:だけ|のみ|だった|でした|です|だ)(?:です|だ)?。?$"
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='oc_count_re = r"^[0-9一二三四五六七八九十]+(?:グラム|ミリリットル|リットル|パック|種類|個|本|冊|枚|丁|袋|曲|つ|杯|キロ|kg|ml|g|L)"'
new='oc_count_re = r"^[0-9０-９一二三四五六七八九十百千万]+(?:グラム|ミリリットル|リットル|パック|種類|個|本|冊|枚|丁|袋|曲|つ|杯|キロ|kg|ml|g|L)"'
assert s.count(old)==1
s=s.replace(old,new,1)
old='(?P<count>[0-9]+|[一二三四五六七八九十]{1,2})(?P<unit>'
assert s.count(old)==3
s=s.replace(old,'(?P<count>(?:[0-9０-９]+|[一二三四五六七八九十百千万]+))(?P<unit>')
p.write_text(s)
print('counter correction widened')
