from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    movement_object = re.search(r"(?:に|へ)(?:" + "|".join(MOVEMENT_TE_ACTIONS) + r")(?P<object>[^をはがにへでと、。]{1,15})を", event)
    if movement_object:
        return [movement_object.group("object")]'''
new='''    movement_object = re.search(r"(?:に|へ)(?:" + "|".join(MOVEMENT_TE_ACTIONS) + r")(?P<object>[^をはがにへでと、。]{1,15})を", event)
    if movement_object:
        # the early return bypasses every extraction below, so pre-movement adjuncts were never
        # indexed: `母と計測館に行って映画を見た` denied `母の経験は？` — write-ack lying. scan the
        # pre-movement segment for companion/place heads; the destination itself ends in に/へ
        # so it never matches these patterns
        mv_topics = [movement_object.group("object")]
        pre_segment = event[:movement_object.start()]
        pre_segment = re.sub(r"^(" + EVENT_TIME_PATTERN + r")", "", pre_segment)
        for mv_companion in re.findall(r"(" + EVENT_COMPANION_CORE + r")と", pre_segment):
            if mv_companion not in mv_topics:
                mv_topics.append(mv_companion)
        for mv_place in re.findall(r"([^をはがにへでとて、。]{1,10})で", pre_segment):
            if mv_place and mv_place + "で" not in ACTIVITY_TE_ACTIONS and mv_place not in mv_topics:
                mv_topics.append(mv_place)
        return mv_topics'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1109 applied')
