from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        tari = re.fullmatch(r"(?P<time>" + EVENT_TIME_PATTERN + r")?(?P<stem>[^をはがにへ？\\s、。]{2,15}?[ただ])り(?P<aux>した|しました)(?:よね|よ|ね|の)?。?", content)
        if tari:
            stem = tari.group("stem")
            topic = EVENT_INTRANSITIVE_ACTION_TOPICS.get(stem)
            if not topic and stem.endswith("した") and len(stem) > 2:
                topic = stem[:-2]
            if topic and "たり" not in stem:
                return topic, (tari.group("time") or "") + stem + "り" + tari.group("aux")
            return None'''
new='''        # adjuncts (`母と泳いだりした`/`計測館で泳いだりした`) ride the same slots as the chain
        # frames — the surface asserts the shared activity and the place, both truthful on the
        # verbatim echo; the companion/place compound extraction picks them up for free
        tari = re.fullmatch(r"(?P<time>" + EVENT_TIME_PATTERN + r")?" + EVENT_SUBJECT_PATTERN + EVENT_COMPANION_PATTERN + EVENT_PLACE_PATTERN + EVENT_COMPANION_AFTER_PATTERN + r"(?P<stem>[^をはがにへ？\\s、。]{2,15}?[ただ])り(?P<aux>した|しました)(?:よね|よ|ね|の)?。?", content)
        if tari:
            stem = tari.group("stem")
            topic = EVENT_INTRANSITIVE_ACTION_TOPICS.get(stem)
            if not topic and stem.endswith("した") and len(stem) > 2:
                topic = stem[:-2]
            if topic and "たり" not in stem:
                return topic, (tari.group("time") or "") + event_adjunct_from_match(tari) + stem + "り" + tari.group("aux")
            return None'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1084 applied')
