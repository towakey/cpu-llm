from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        if drop_wo:
            drop_count = drop_wo.group("topic") + (drop_wo.groupdict().get("quantity_late") or "")
            if re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)回", drop_count) and drop_wo.group("action") in ("確認した", "確認しました", "予約した", "予約しました", "やった", "やりました"):
                drop_wo = None
'''
new='''        if drop_wo:
            drop_count = drop_wo.group("topic") + (drop_wo.groupdict().get("quantity_late") or "")
            if (re.fullmatch(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)回", drop_count) or LENGTH_QUANTITY_FULL_RE.fullmatch(drop_count)) and drop_wo.group("action") in ("確認した", "確認しました", "予約した", "予約しました", "やった", "やりました"):
                drop_wo = None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        drop_wo = EVENT_DROP_WO_WRITE_RE.fullmatch(surrogate)
        if not drop_wo:
            continue
        time_word = negative_write_time(drop_wo)
'''
new='''        drop_wo = EVENT_DROP_WO_WRITE_RE.fullmatch(surrogate)
        if not drop_wo:
            continue
        drop_quantity = drop_wo.group("topic") + (drop_wo.groupdict().get("quantity_late") or "")
        if LENGTH_QUANTITY_FULL_RE.fullmatch(drop_quantity) and positive_action in ("確認した", "確認しました", "予約した", "予約しました", "やった", "やりました"):
            return None
        time_word = negative_write_time(drop_wo)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''            qc_topic, qc_event = quantity_correction_write
            qc_parts = intransitive_event_action_parts(qc_topic, qc_event)
            qc_object_parts = object_event_action_parts(qc_topic, qc_event)
        else:
            qc_topic, qc_event = None, raw_rest
            qc_parts = qc_object_parts = None
        if (qc_parts or qc_object_parts or qc_suru_quantity) and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
'''
new='''            qc_topic, qc_event = quantity_correction_write
            qc_parts = intransitive_event_action_parts(qc_topic, qc_event)
            qc_object_parts = object_event_action_parts(qc_topic, qc_event)
            qc_suru_parts = suru_event_action_parts(qc_topic, qc_event)
        else:
            qc_topic, qc_event = None, raw_rest
            qc_parts = qc_object_parts = qc_suru_parts = None
        if (qc_parts or qc_object_parts or qc_suru_parts or qc_suru_quantity) and DISCOURSE_LAST_EVENT and len(DISCOURSE_LAST_EVENTS) == 1 and DISCOURSE_LAST_EVENTS[0] == DISCOURSE_LAST_EVENT:
'''
assert s.count(old)==1
s=s.replace(old,new,1)
anchor='''                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
    replacement = EVENT_REPLACEMENT_RE.fullmatch(rest)
'''
insert='''                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
            old_suru_parts = suru_event_action_parts(topic, old_event) if topic and old_event and not event_is_negative(old_event) and not event_is_future(old_event) and len(event_date_counts(old_event)) <= 1 else None
            if old_suru_parts and qc_suru_parts and topic == qc_topic:
                input_quantity, input_adjunct, input_bare = split_event_action_quantity(qc_suru_parts[0])
                old_quantity, old_adjunct, old_bare = split_event_action_quantity(old_suru_parts[0])
                input_time = event_time_prefix(qc_event)
                same_time = not input_time or input_time == event_time_prefix(old_event)
                same_action = past_action_surface_match(qc_suru_parts[1], old_suru_parts[1])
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
'''
assert s.count(anchor)==1
s=s.replace(anchor,insert,1)
p.write_text(s)
print('impl patched')
