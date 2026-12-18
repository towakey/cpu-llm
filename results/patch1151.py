from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# insert right after normalized is computed (line ~309 area) — before any frame can grab it.
# anchor on the normalized assignment line
old='''    normalized = re.sub(r"^(" + EVENT_TIME_PATTERN + r")の?((?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃|すぎ|過ぎ)?に)", lambda m: m.group(1) + m.group(2), normalize_event_text(content))'''
new='''    normalized = re.sub(r"^(" + EVENT_TIME_PATTERN + r")の?((?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃|すぎ|過ぎ)?に)", lambda m: m.group(1) + m.group(2), normalize_event_text(content))
    # bare eval adjective write (`面白かった`/`つまらなかった` standalone): the user is
    # evaluating the write-adjacent event — negative forms otherwise corrupt into self-keyed
    # fake events through the negative frames (`つまらなかった` keyed under itself, reachable
    # by nothing — write-ack lying) while positive forms fell honest-None. attaching the eval
    # to the adjacent event's topic converges both polarities onto the explicit-topic eval
    # memory path (`映画は面白かった`). 疲れた is excluded — it is a first-person experiential
    # state owned by the intransitive frame, not an evaluation of the adjacent event. without
    # adjacency the eval has no referent and stays honest-None
    bare_eval_write = re.fullmatch(r"(?P<adj>" + EVAL_ADJ_WRITE_LEXICON + r")(?:。)?", normalized)
    if bare_eval_write and bare_eval_write.group("adj") != "疲れた":
        if DISCOURSE_WRITE_ADJACENT_EVENT:
            be_topic = topic_for_event(DISCOURSE_WRITE_ADJACENT_EVENT)
            if be_topic:
                return be_topic, be_topic + "は" + bare_eval_write.group("adj")
        return None'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1151 applied')
