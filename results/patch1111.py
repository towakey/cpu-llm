from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    + r"(?P<negobj>[^をはがにへ？\\s、。]{1,15})を(?P<stem>[^をはがにへ？\\s、。]{1,10})ずに(?P<action>[^をはがにへ？\\s、。]{1,15}(?:た|だ|ました))(?:よね|よ|ね|の)?。?$"'''
new='''    # main-clause adjunct slot: `映画を見ずに母と寝た` — the companion belongs to the main
    # clause but sits after ずに, where the regex had no slot — the write fell to honest-None
    # even though the surface is a truthful statement (coverage-side of write-ack lying).
    # the canonical surface keeps the adjunct inside the main clause before the action
    + r"(?P<negobj>[^をはがにへ？\\s、。]{1,15})を(?P<stem>[^をはがにへ？\\s、。]{1,10})ずに(?P<zmainadj>(?:[^をはがにへ？\\s、。]{1,10}(?:に|で|と|へ))+)?(?P<action>[^をはがにへ？\\s、。]{1,15}(?:た|だ|ました))(?:よね|よ|ね|の)?。?$"'''
assert s.count(old)==1
s=s.replace(old,new,1)
old2='''    event = (
        time_word
        + event_adjunct_from_match(match)
        + match.group("negobj")
        + "を"
        + stem
        + "ずに"
        + match.group("action")
    )
    return topic, event'''
new2='''    event = (
        time_word
        + event_adjunct_from_match(match)
        + match.group("negobj")
        + "を"
        + stem
        + "ずに"
        + (match.group("zmainadj") or "")
        + match.group("action")
    )
    return topic, event'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patch1111 applied')
