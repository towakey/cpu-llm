from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    bare_count = BARE_COUNT_CORRECTION_RE.fullmatch(raw_rest)
    if bare_count:
'''
new='''    objectless_count_time = event_time_prefix(rest)
    objectless_count_quantity, objectless_count_adjunct, objectless_count_action = split_event_action_quantity(rest[len(objectless_count_time):])
    if objectless_count_quantity and count_quantity_value(objectless_count_quantity) is not None and objectless_count_action in ("した", "しました", "やった", "やりました"):
        # time/adjunct-bearing objectless count correction (`いや、昨日5回した` /
        # `いや、母と5回やった`): the light verb itself still carries no topic, so the
        # extra evidence may only confirm the one live target, never select a new event
        if not DISCOURSE_LAST_EVENT or not topic_for_event(DISCOURSE_LAST_EVENT) or len(DISCOURSE_LAST_EVENTS) != 1 or DISCOURSE_LAST_EVENTS[0] != DISCOURSE_LAST_EVENT:
            return None
        topic, old_event, target_date = bare_correction_target()
        if not old_event or event_is_negative(old_event) or event_is_future(old_event) or len(event_date_counts(old_event)) > 1:
            return None
        if objectless_count_time and objectless_count_time != event_time_prefix(old_event):
            return None
        if objectless_count_adjunct and objectless_count_adjunct not in old_event:
            return None
        return "count", topic, old_event, count_quantity_value(objectless_count_quantity), target_date
    bare_count = BARE_COUNT_CORRECTION_RE.fullmatch(raw_rest)
    if bare_count:
'''
assert s.count(old)==1
p.write_text(s.replace(old,new,1))
print('impl patched')
