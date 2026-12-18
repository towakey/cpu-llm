from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    + r"(?P<bg>[^をはがにへ？\\s、。]{1,10})ながら(?P<object>[^をはがにへ？\\s、。]{1,15})を(?P<action>[^をはがにへ？\\s、。]{1,15}(?:た|だ|ました))(?:よね|よ|ね|の)?。?$"
)


def parse_nagara_chain_write(normalized):'''
new='''    + r"(?P<bg>[^をはがにへ？\\s、。]{1,10})ながら(?P<object>[^をはがにへ？\\s、。]{1,15})を(?P<action>[^をはがにへ？\\s、。]{1,15}(?:た|だ|ました|いない|なかった|ませんでした))(?:よね|よ|ね|の)?。?$"
)


def parse_nagara_chain_write(normalized):'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1090 applied')
