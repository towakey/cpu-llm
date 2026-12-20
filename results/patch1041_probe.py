from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='r"^(?P<q>(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|度|キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m))(?P<rest>[^をはがにへ？\\s、。]{2,})$"'
new='r"^(?P<q>(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|度|時間半|時間|分間|分半|分|キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m))(?P<rest>[^をはがにへ？\\s、。]{2,})$"'
assert s.count(old)==1,s.count(old)
p.write_text(s.replace(old,new,1))
print('ni-drop duration quantity lead added')
