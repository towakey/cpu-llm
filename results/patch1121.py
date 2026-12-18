from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    + r"(?P<negobj>[^をはがにへ？\s、。]{1,15})を(?P<stem>[^をはがにへ？\s、。]{1,10})ずに(?P<zmainadj>(?:[^をはがにへ？\s、。]{1,10}(?:に|で|と|へ))+)?(?P<action>[^をはがにへ？\s、。]{1,15}(?:た|だ|ました))(?:よね|よ|ね|の)?。?$"'''
new='''    # ないで is the same negated-non-action connective as ずに with the same stem shape
    # (`見ないで`=`見+ないで`/`見ずに`=`見+ずに`) — accepting both and reconstructing with
    # canonical ずに is the polite-normalization precedent (`見ました`→`見た`): the stored
    # surface is a truthful restatement and every downstream frame (indexing, inverse
    # recomposition, object correction) composes for free
    + r"(?P<negobj>[^をはがにへ？\s、。]{1,15})を(?P<stem>[^をはがにへ？\s、。]{1,10})(?:ずに|ないで)(?P<zmainadj>(?:[^をはがにへ？\s、。]{1,10}(?:に|で|と|へ))+)?(?P<action>[^をはがにへ？\s、。]{1,15}(?:た|だ|ました))(?:よね|よ|ね|の)?。?$"'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1121 applied')
