from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def parse_negative_drop_wo_write(normalized):
'''
new='''def invalid_transport_drop_wo_topic(topic, action):
    # `猫病院連れて行った` compresses 猫を病院に, not transport of a hospital object.
    # keep the explicit を-marked assertion path untouched; this guard is only for wo-drop fusion
    return bool(action.startswith("連れ") and topic.endswith("病院"))


def parse_negative_drop_wo_write(normalized):
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        topic = canonical_event_topic(raw_topic)
        if topic is None:
            return None
        event = time_word + clock_only_place(drop_wo) + topic + "を" + event_adjunct_from_match(drop_wo, skip_clock_place=True) + negative_action
'''
new='''        topic = canonical_event_topic(raw_topic)
        if topic is None or invalid_transport_drop_wo_topic(topic, positive_action):
            return None
        event = time_word + clock_only_place(drop_wo) + topic + "を" + event_adjunct_from_match(drop_wo, skip_clock_place=True) + negative_action
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        if drop_wo and re.search(r"[^てで][てで].", drop_wo.group("topic")):
            drop_wo = None
        drop_wo_bare_weekday = drop_wo and re.fullmatch(r"[月火水木金土日]曜(?:日)?", drop_wo.group("time") or "")
'''
new='''        if drop_wo and re.search(r"[^てで][てで].", drop_wo.group("topic")):
            drop_wo = None
        if drop_wo and invalid_transport_drop_wo_topic(drop_wo.group("topic"), drop_wo.group("action")):
            drop_wo = None
        drop_wo_bare_weekday = drop_wo and re.fullmatch(r"[月火水木金土日]曜(?:日)?", drop_wo.group("time") or "")
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('guard patched')
