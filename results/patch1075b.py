from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        + r")に(?P<dest>[^をはがにへでと、。]{1,15})(?:に|へ)(?:" + MOVEMENT_VERB_PAST + r"|" + movement_negative + r")",
        event,
    )'''
new='''        + r")に(?P<dest>[^をはがにへでと、。]{1,15})(?:に|へ)(?:" + MOVEMENT_VERB_PAST + r"|" + movement_negative + r"|" + MOVEMENT_VERB_FUTURE + r"(?:予定)?)",
        event,
    )'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1075b applied')
