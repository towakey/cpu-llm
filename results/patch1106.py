from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    + r"(?P<bg>[^をはがにへ？\\s、。]{1,10})ながら(?P<object>[^をはがにへ？\\s、。]{1,15})を(?P<action>[^をはがにへ？\\s、。]{1,15}(?:た|だ|ました|いない|なかった|ませんでした))(?:よね|よ|ね|の)?。?$"'''
new='''    # main-clause adjunct slot: `走りながら家で音楽を聞いた`/`…母と音楽を聞いた` — without it
    # the object charset (which cannot exclude で/と — list objects and valid nouns need them)
    # fused the adjunct into a fake topic (`家で音楽`/`母と音楽`) behind a write ack. the fused
    # chunk is a particle-terminated adjunct sequence, preserved verbatim after the first を —
    # the canonical adjunct position — so both the surface and the extraction stay truthful
    + r"(?P<bg>[^をはがにへ？\\s、。]{1,10})ながら(?P<mainadj>(?:[^をはがにへ？\\s、。]{1,10}(?:に|で|と|へ))+)?(?P<object>[^をはがにへ？\\s、。]{1,15})を(?P<action>[^をはがにへ？\\s、。]{1,15}(?:た|だ|ました|いない|なかった|ませんでした))(?:よね|よ|ね|の)?。?$"'''
assert s.count(old)==1, s.count(old)
s=s.replace(old,new,1)
old2='''    event = (
        time_word
        + event_adjunct_from_match(match)
        + bg
        + "ながら"
        + match.group("object")
        + "を"
        + match.group("action")
    )
    return match.group("object"), event'''
new2='''    event = (
        time_word
        + event_adjunct_from_match(match)
        + bg
        + "ながら"
        + match.group("object")
        + "を"
        + (match.group("mainadj") or "")
        + match.group("action")
    )
    return match.group("object"), event'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patch1106 applied')
