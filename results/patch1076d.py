from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    events[events.index(event)] = new_event
    counts = experience_index.get(EVENT_COUNT_KEY, {})'''
new='''    # the old surface may be indexed under compound keys (chains, purpose destinations,
    # location adjuncts): drop it everywhere, then index the rewritten surface under ITS
    # compound topics. without both halves a correction either leaks the stale surface under
    # the extra key (`電車の経験は？` echoing the pre-correction means) or the new adjunct
    # becomes unreachable
    for extra_topic in list(experience_index):
        if extra_topic.startswith("__") or extra_topic == topic:
            continue
        extra_events = experience_index[extra_topic]
        if isinstance(extra_events, list) and event in extra_events:
            extra_events.remove(event)
            if not extra_events:
                experience_index.pop(extra_topic, None)
    for extra in event_compound_topics(new_event):
        if extra == topic:
            continue
        extra_events = experience_index.setdefault(extra, [])
        if new_event not in extra_events:
            extra_events.append(new_event)
    events[events.index(event)] = new_event
    counts = experience_index.get(EVENT_COUNT_KEY, {})'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1076d applied')
