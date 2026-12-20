from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''LENGTH_QUANTITY_FULL_RE = re.compile(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)")
'''
new='''LENGTH_QUANTITY_FULL_RE = re.compile(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)")
TIME_DURATION_QUANTITY_FULL_RE = re.compile(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:時間半|時間|分間|分半|分)")
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    event_quantity = split_event_action_quantity(event_parts[0])[0]
    if not event_quantity or not LENGTH_QUANTITY_FULL_RE.fullmatch(event_quantity):
        return True
    query_quantity = split_event_action_quantity(query_parts[0])[0]
    return bool(query_quantity) and length_quantity_scope_key(query_quantity) == length_quantity_scope_key(event_quantity)
'''
new='''    event_quantity = split_event_action_quantity(event_parts[0])[0]
    if not event_quantity or not (LENGTH_QUANTITY_FULL_RE.fullmatch(event_quantity) or TIME_DURATION_QUANTITY_FULL_RE.fullmatch(event_quantity)):
        return True
    query_quantity = split_event_action_quantity(query_parts[0])[0]
    return bool(query_quantity) and quantity_notation_scope_key(query_quantity) == quantity_notation_scope_key(event_quantity)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        time_word = negative_write_time(movement)
        if time_word is None or movement.groupdict().get("quantity"):
            return None
'''
new='''        time_word = negative_write_time(movement)
        quantity = movement.groupdict().get("quantity") or ""
        if time_word is None or (quantity and not TIME_DURATION_QUANTITY_FULL_RE.fullmatch(quantity)):
            return None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        event = time_word + event_adjunct_from_match(movement) + topic + movement.group("particle") + negative_action
        return topic, event
'''
new='''        event = time_word + event_adjunct_from_match(movement) + quantity + topic + movement.group("particle") + negative_action
        return topic, event
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''            ni_drop = re.fullmatch(
                r"(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
                r"(?P<topic>[^をはがにへ？\\s、。]{1,10}?)(?P<action>行ってきました|行ってきた|行きました|行った)(?:の)?。?",
                surrogate,
            )
            if not ni_drop or re.fullmatch(EVENT_TIME_PATTERN, ni_drop.group("topic")):
                continue
            time_word = negative_write_time(ni_drop)
            if time_word is None:
                return None
            ni_topic = canonical_event_topic(ni_drop.group("topic"))
            if ni_topic is None:
                continue
            # `どこも行かなかった`: negative-polarity indefinites take に BEFORE も —
            # `どこもに` is nonsense, `どこにも` preserves the meaning exactly
            ni_surface_place = "どこにも" if ni_topic == "どこも" else ni_topic + "に"
            return EVENT_INTRANSITIVE_ACTION_TOPICS["行った"], time_word + ni_surface_place + negative_action
'''
new='''            ni_drop = re.fullmatch(
                r"(?:(?P<time>" + EVENT_TIME_PATTERN + r")[、は]?)?"
                r"(?P<companion>" + EVENT_COMPANION_CORE + r"と)?"
                r"(?:(?P<clock>(?:午前|午後)?(?:[0-9]+|[一二三四五六七八九十]{1,2})時(?:半|ごろ|頃|すぎ|過ぎ)?に))?"
                r"(?P<manner>歩いて|走って|泳いで|自転車で|新幹線で|飛行機で|地下鉄で|タクシーで|バイクで|電車で|バスで|徒歩で|車で)?"
                r"(?P<tadj>[^をはがにへ？\\s、。]{1,10}(?:上がり|終わり|帰り|あがり|おわり|かえり)に)?"
                r"(?P<topic>[^をはがにへ？\\s、。]{1,10}?)(?P<action>行ってきました|行ってきた|行きました|行った)(?:の)?。?",
                surrogate,
            )
            if not ni_drop or re.fullmatch(EVENT_TIME_PATTERN, ni_drop.group("topic")):
                continue
            time_word = negative_write_time(ni_drop)
            if time_word is None:
                return None
            ni_topic_raw = ni_drop.group("topic")
            ni_quantity_prefix = ""
            quantity_lead = re.match(r"^(?P<q>(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:時間半|時間|分間|分半|分|キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m))(?P<rest>[^をはがにへ？\\s、。]{2,})$", ni_topic_raw)
            if quantity_lead:
                ni_quantity_prefix = quantity_lead.group("q")
                ni_topic_raw = quantity_lead.group("rest")
            elif re.match(r"^(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:回|度|時間半|時間|分間|分半|分|キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)", ni_topic_raw):
                continue
            ni_topic_raw = re.sub(r"(?:とか|だけ)$", "", ni_topic_raw)
            ni_topic = canonical_event_topic(ni_topic_raw)
            if ni_topic is None:
                continue
            # `どこも行かなかった`: negative-polarity indefinites take に BEFORE も —
            # `どこもに` is nonsense, `どこにも` preserves the meaning exactly
            ni_surface_place = "どこにも" if ni_topic == "どこも" else ni_topic + "に"
            event = time_word + (ni_drop.groupdict().get("clock") or "") + (ni_drop.group("companion") or "") + (ni_drop.groupdict().get("manner") or "") + (ni_drop.groupdict().get("tadj") or "") + ni_quantity_prefix + ni_surface_place + negative_action
            return ni_topic, event
'''
assert s.count(old)==1,s.count(old)
s=s.replace(old,new,1)
old='''    if NEGATIVE_UNSUPPORTED_MODIFIER_RE.search(modifier_probe):
        return None
'''
new='''    if NEGATIVE_UNSUPPORTED_MODIFIER_RE.search(modifier_probe):
        movement_negative = parse_negative_movement_write(normalized) or parse_negative_intransitive_write(normalized)
        if movement_negative:
            movement_quantity = split_event_action_quantity(movement_event_action_parts(movement_negative[0], movement_negative[1])[0] if movement_event_action_parts(movement_negative[0], movement_negative[1]) else "")[0]
            if movement_quantity and TIME_DURATION_QUANTITY_FULL_RE.fullmatch(movement_quantity):
                return movement_negative
        return None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('negative duration movement probe patch applied')
