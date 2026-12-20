from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    if "を" not in content:
        tari = re.fullmatch(r"(?P<time>" + EVENT_TIME_PATTERN + r")?(?P<stem>[^をはがにへ？\\s、。]{2,15}?)り(?P<aux>した|しました)(?:よね|よ|ね|の)?。?", content)
        if tari:
            stem = tari.group("stem")
            topic = EVENT_INTRANSITIVE_ACTION_TOPICS.get(stem)
            if not topic and stem.endswith("した") and len(stem) > 2:
                topic = stem[:-2]
            if topic and "たり" not in stem:
                return topic, (tari.group("time") or "") + stem + "り" + tari.group("aux")
            return None'''
new='''    if "を" not in content:
        # the stem must end in た/だ (the verb-past the たり auxiliary attaches to) — without
        # this anchor a plain り-ending suru noun (`荷造りした`) collides with the shape and
        # legitimate writes rejected. non-た/だ stems fall through to the generic parse
        tari = re.fullmatch(r"(?P<time>" + EVENT_TIME_PATTERN + r")?(?P<stem>[^をはがにへ？\\s、。]{2,15}?[ただ])り(?P<aux>した|しました)(?:よね|よ|ね|の)?。?", content)
        if tari:
            stem = tari.group("stem")
            topic = EVENT_INTRANSITIVE_ACTION_TOPICS.get(stem)
            if not topic and stem.endswith("した") and len(stem) > 2:
                topic = stem[:-2]
            if topic and "たり" not in stem:
                return topic, (tari.group("time") or "") + stem + "り" + tari.group("aux")
            return None'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1074c applied')
