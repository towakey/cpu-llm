from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
length_units='キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m'
duration_units='時間半|時間|分間|分半|分'
other_units='杯|個|枚|本|冊|匹|口'
broad='[0-9０-９]+|[一二三四五六七八九十百千万]+'
narrow='[0-9]+|[一二三四五六七八九十]'
length_re='(?:'+broad+')(?:'+length_units+')'
narrow_duration_re='(?:'+narrow+')(?:'+duration_units+')'
narrow_other_re='(?:'+narrow+')(?:'+duration_units+'|'+other_units+')'
old='(?P<duration>(?:'+broad+')(?:'+duration_units+'|'+length_units+'|'+other_units+'))'
new='(?P<duration>(?:'+length_re+'|'+narrow_other_re+'))'
assert s.count(old)==1
s=s.replace(old,new,1)
old='DURATION_QUANTITY_FULL_RE = re.compile(r"(?:'+broad+')(?:'+duration_units+'|'+length_units+'|'+other_units+')$")'
new='DURATION_QUANTITY_FULL_RE = re.compile(r"(?:'+length_re+'|'+narrow_other_re+')$")'
assert s.count(old)==1
s=s.replace(old,new,1)
old='ACTION_QUANTITY_CORRECTION_FULL_RE = re.compile(r"(?:'+broad+')(?:'+duration_units+'|'+length_units+')$")'
new='ACTION_QUANTITY_CORRECTION_FULL_RE = re.compile(r"(?:'+length_re+'|'+narrow_duration_re+')$")'
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('duration correction scope narrowed')
