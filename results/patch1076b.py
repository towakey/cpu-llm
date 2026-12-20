from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    for match in re.finditer(r"(?<![後あと])(?P<loc>[^をはがにへでと、。]{1,15}?)(?<![いん])で", event):
        loc = match.group("loc")
        if loc and loc not in topics:
            topics.append(loc)'''
new='''    for loc in re.findall(r"([^をはがにへでと、。]{1,15})で", event):
        # strip the fused time prefix (`昨日計測館で泳いだ` — no boundary separates them on the
        # canonical surface) and reject false positives: verb te-forms end in い/ん before で
        # (`泳いで`/`遊んで`), chain markers in 後/あと (`見た後で`)
        loc = re.sub(r"^(?:" + EVENT_TIME_PATTERN + r")", "", loc)
        if loc.endswith(("後", "あと")) or loc[-1:] in ("い", "ん"):
            continue
        if loc and loc not in topics:
            topics.append(loc)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1076b applied')
