from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def topic_for_event(event):
    return next((topic for topic, events in experience_index.items() if not topic.startswith("__") and event in events), None)'''
new='''def topic_for_event(event):
    # with compound indexing an event sits under several keys; the FIRST scan hit is not the
    # primary topic — an older unrelated write may have created the compound key earlier in
    # dict order (`68日前電車で会社に行った` creates 電車; a later `電車で実家行った` then scans
    # as 電車-primary and means-corrections rewrite the wrong key). compound topics are
    # derived from the surface itself, so the primary key is the one NOT derived
    compounds = set(event_compound_topics(event))
    primary = next((topic for topic, events in experience_index.items() if not topic.startswith("__") and event in events and topic not in compounds), None)
    if primary:
        return primary
    return next((topic for topic, events in experience_index.items() if not topic.startswith("__") and event in events), None)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1076f applied')
