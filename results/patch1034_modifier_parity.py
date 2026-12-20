from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''EVENT_COUNTER_COMPOUND_RE = re.compile(r"(?:[0-9]+|[一二三四五六七八九十])(?:回(?:戦|目|生)|時間目)")
'''
new='''EVENT_COUNTER_COMPOUND_RE = re.compile(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回(?:戦|目|生)|時間目)")
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    content = re.sub(r"((?:[0-9]+|[一二三四五六七八九十百千万]{1,4})(?:分|時間|キロ|km|杯|回|個|冊|枚|人|本|度|歩|m|メートル|円|リットル|L|グラム|g|kg))(?:ぐらい|くらい|ばかり|ほど|以上|だけ|未満|程度|弱|近く|も|きっかり|余り|あまり|ぴったり)", lambda m: m.group(1), content)
'''
new='''    content = re.sub(r"((?:[0-9０-９]+|[一二三四五六七八九十百千万]{1,4})(?:分|時間|キロ|km|杯|回|個|冊|枚|人|本|度|歩|m|メートル|円|リットル|L|グラム|g|kg))(?:ぐらい|くらい|ばかり|ほど|以上|だけ|未満|程度|弱|近く|も|きっかり|余り|あまり|ぴったり)", lambda m: m.group(1), content)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('modifier parity patched')
