from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# bare quantity replacement already covers duration and some volume counters; add the length family
old='r"^(?P<duration>(?:[0-9]+|[一二三四五六七八九十])(?:時間半|時間|分間|分半|分|杯|個|枚|本|冊|匹|口))(?:だけ|のみ|だった|でした|です|だ)(?:です|だ)?。?$"'
new='r"^(?P<duration>(?:[0-9]+|[一二三四五六七八九十])(?:時間半|時間|分間|分半|分|キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m|杯|個|枚|本|冊|匹|口))(?:だけ|のみ|だった|でした|です|だ)(?:です|だ)?。?$"'
assert s.count(old)==1
s=s.replace(old,new,1)
old='DURATION_QUANTITY_FULL_RE = re.compile(r"(?:[0-9]+|[一二三四五六七八九十])(?:時間半|時間|分間|分半|分|杯|個|枚|本|冊|匹|口)$")'
new='DURATION_QUANTITY_FULL_RE = re.compile(r"(?:[0-9]+|[一二三四五六七八九十])(?:時間半|時間|分間|分半|分|キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m|杯|個|枚|本|冊|匹|口)$")\nACTION_QUANTITY_CORRECTION_FULL_RE = re.compile(r"(?:[0-9]+|[一二三四五六七八九十])(?:時間半|時間|分間|分半|分|キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)$")'
assert s.count(old)==1
s=s.replace(old,new,1)
# full-action quantity correction (`いや、50メートル泳いだ`) rewrites only the quantity slot
# of the one live same-action intransitive target. insert just before generic replacement/write handling
old='''    replacement = EVENT_REPLACEMENT_RE.fullmatch(rest)
    if replacement:
        return replacement_correction(replacement, replacement.group("positive"))
'''
new='''    quantity_correction_write = parse_event_write(raw_rest)
    if quantity_correction_write and not event_is_negative(quantity_correction_write[1]) and not event_is_future(quantity_correction_write[1]):
        qc_topic, qc_event = quantity_correction_write
        qc_parts = intransitive_event_action_parts(qc_topic, qc_event)
        if qc_parts and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
            topic, old_event, target_date = bare_correction_target()
            old_parts = intransitive_event_action_parts(topic, old_event) if topic and old_event and not event_is_negative(old_event) and not event_is_future(old_event) else None
            if old_parts and topic == qc_topic:
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_parts[0])
                old_quantity, old_adjunct, old_bare = split_event_action_quantity(old_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not input_time or input_time == event_time_prefix(old_event)
                same_action = past_action_surface_match(qc_parts[1], old_parts[1])
                adjunct_ok = not input_adjunct or input_adjunct == old_adjunct
                if (
                    same_time and same_action and adjunct_ok
                    and input_quantity and old_quantity and input_quantity != old_quantity
                    and not input_bare and not old_bare
                    and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(input_quantity)
                    and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(old_quantity)
                ):
                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
    replacement = EVENT_REPLACEMENT_RE.fullmatch(rest)
    if replacement:
        return replacement_correction(replacement, replacement.group("positive"))
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
