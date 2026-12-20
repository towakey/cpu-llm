from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# exact length-quantity negatives can be stored verbatim under the verb-stem topic. duration/count
# stay unsupported because their negative scope is a separate design question
old='''        time_word = negative_write_time(intransitive)
        if time_word is None or intransitive.groupdict().get("quantity"):
            return None
        topic = EVENT_INTRANSITIVE_ACTION_TOPICS[intransitive.group("action")]
        event = time_word + event_adjunct_from_match(intransitive) + negative_action
        return topic, event
'''
new='''        time_word = negative_write_time(intransitive)
        quantity = intransitive.groupdict().get("quantity") or ""
        if time_word is None or (quantity and not re.fullmatch(r"(?:[0-9]+|[一二三四五六七八九十])(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)", quantity)):
            return None
        topic = EVENT_INTRANSITIVE_ACTION_TOPICS[intransitive.group("action")]
        event = time_word + event_adjunct_from_match(intransitive) + quantity + negative_action
        return topic, event
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# quantity+godan stem is a verb fragment, never an existence noun: keep the existence-negative
# frame from claiming it before the negative-event parser
old='''    if existence_negative and existence_negative.group("topic") in ("泳", "騒", "脱", "注", "磨", "嗅"):
        existence_negative = None
'''
new='''    if existence_negative and (
        existence_negative.group("topic") in ("泳", "騒", "脱", "注", "磨", "嗅")
        or re.fullmatch(EVENT_QUANTITY_CORE + r"(?:泳|騒|脱|注|磨|嗅)", existence_negative.group("topic"))
    ):
        existence_negative = None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
