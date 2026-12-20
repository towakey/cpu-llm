from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def valid_quantity_write(event):
    for match in re.finditer(r"([0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)", event):
'''
new='''def valid_quantity_write(event):
    for match in re.finditer(r"([0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|度|人前|時間半|時間|分間|分半|杯|分|キロメートル|センチメートル|ミリメートル|メートル|キログラム|グラム|ミリリットル|リットル|パック|個|本|冊|枚|丁|袋|曲|つ|種類|キロ|センチ|km|cm|mm|kg|g|ml|cc|L|m)", event):
'''
assert s.count(old)==1
p.write_text(s.replace(old,new,1))
print('counter numeral validation widened')
