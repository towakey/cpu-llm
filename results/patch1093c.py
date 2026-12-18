from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''            fragment = re.fullmatch(r"(?P<adjunct>(?:[^をはがにへと、。]{1,10}(?:に|で|と|へ))+)(?P<action>[^をはがにへでと、。]{1,15}(?:た|だ|ました))(?:よね|よ|ね|の)?。?", raw_rest)
            if fragment and "を" in adjacent and not event_is_negative(adjacent):'''
new='''            fragment = re.fullmatch(r"(?P<adjunct>(?:[^をはがにへと、。]{1,10}(?:に|で|と|へ))+)(?P<action>[^をはがにへでと、。]{1,15}(?:た|だ|ました))(?:よね|よ|ね|の)?。?", raw_rest)
            # negative corrections (`いや、しませんでした`) fragment-match as `しませんで`+`した` —
            # they belong to the negative machinery, never to adjunct substitution
            if fragment and re.search(r"(?:ません|ない)で$|ず$", fragment.group("adjunct")):
                fragment = None
            if fragment and "を" in adjacent and not event_is_negative(adjacent):'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1093c applied')
