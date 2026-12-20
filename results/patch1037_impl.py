from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''            quantity_lead = re.match(r"^(?P<q>(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|度))(?P<rest>[^をはがにへ？\s、。]{2,})$", ni_topic_raw)
'''
new='''            quantity_lead = re.match(r"^(?P<q>(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|度|キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m))(?P<rest>[^をはがにへ？\s、。]{2,})$", ni_topic_raw)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('ni-drop length extraction patched')
