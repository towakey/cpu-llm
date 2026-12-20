from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    for loc in re.findall(r"([^をはがにへでと、。]{1,15})で", event):
        # strip the fused time prefix (`昨日計測館で泳いだ` — no boundary separates them on the
        # canonical surface) and reject false positives: verb te-forms end in い/ん before で
        # (`泳いで`/`遊んで`), chain markers in 後/あと (`見た後で`)
        loc = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", loc)
        if loc.endswith(("後", "あと")) or loc[-1:] in ("い", "ん"):
            continue
        if loc and loc not in topics:
            topics.append(loc)
    return topics'''
new='''    for loc in re.findall(r"([^をはがにへでと、。]{1,15})で", event):
        # strip the fused time prefix (`昨日計測館で泳いだ` — no boundary separates them on the
        # canonical surface) and reject false positives: verb te-forms end in い/ん before で
        # (`泳いで`/`遊んで`), chain markers in 後/あと (`見た後で`). a candidate ending in ま is
        # the まで goal particle fused (`計測館まで` -> `計測館ま`) — place nouns ending in ま
        # (埼玉) are the rare casualty, the particle is systematic corruption
        loc = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", loc)
        if loc.endswith(("後", "あと")) or loc[-1:] in ("い", "ん", "ま"):
            continue
        if loc and loc not in topics:
            topics.append(loc)
    # goal/source movement adjuncts (`計測館まで歩いた`/`計測館から歩いた`): the surface asserts
    # the place as the walk's goal or origin — a truthful retrieval key either way. clocks and
    # chain markers (`見てから`/`これから`) are filtered; the てから marker is already excluded
    # because chained surfaces return above
    for goal in re.findall(r"([^をはがにへでと、。]{1,15}?)(?:まで|から)", event):
        goal = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", goal)
        if goal.endswith(("後", "あと", "これ", "それ", "あれ")) or re.fullmatch(r"(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃)?", goal):
            continue
        if goal and goal not in topics:
            topics.append(goal)
    return topics'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1079 applied')
