from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    # goal/source movement adjuncts (`計測館まで歩いた`/`計測館から歩いた`)'''
new='''    # generalized movement destination (`子供を連れて計測館に行った`/`傘を持って計測館に行った`):
    # the surface asserts the arrival at the destination regardless of what was transported —
    # indexing only the transported object denies `計測館の経験は？` a memory that exists.
    # recipient に (`母に送った`) never collides: transfer verbs are not movement verbs
    movement_terminal = "|".join(sorted(set((MOVEMENT_VERB_PAST + "|" + MOVEMENT_VERB_FUTURE).split("|")) | set(MOVEMENT_NEGATIVE_TO_POSITIVE), key=len, reverse=True))
    dest_match = re.search(r"([^をはがにへでと、。]{1,15})(?:に|へ)(?:" + movement_terminal + r")(?:予定)?$", event)
    if dest_match:
        dest = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", dest_match.group(1))
        if dest and dest not in topics:
            topics.append(dest)
    # goal/source movement adjuncts (`計測館まで歩いた`/`計測館から歩いた`)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1080 applied')
