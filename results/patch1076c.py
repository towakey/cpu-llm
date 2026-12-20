from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# 1. guards use chain-only semantics: compound-index keys are retrieval keys, not multi-event
#    markers. purpose/location events are single events and must keep correction coverage
old1='    if not positive_event or not target_date or event_is_negative(positive_event) or event_is_future(positive_event) or event_compound_topics(positive_event):'
new1='    if not positive_event or not target_date or event_is_negative(positive_event) or event_is_future(positive_event) or _event_compound_topics_core(positive_event):'
assert s.count(old1)==1
s=s.replace(old1,new1,1)
old2='    if not negative_event or (not target_date and not timeless_te_negative) or not event_is_negative(negative_event) or event_is_future(negative_event) or event_compound_topics(negative_event):'
new2='    if not negative_event or (not target_date and not timeless_te_negative) or not event_is_negative(negative_event) or event_is_future(negative_event) or _event_compound_topics_core(negative_event):'
assert s.count(old2)==1
s=s.replace(old2,new2,1)
old3='''    # only same-date/action-frame contradictions whose adjunct constraints conflict
    # are auto-resolved. quantity/scope/range/compound semantics stay conservative
    if event_is_future(event) or event_compound_topics(event):'''
new3='''    # only same-date/action-frame contradictions whose adjunct constraints conflict
    # are auto-resolved. quantity/scope/range/compound semantics stay conservative.
    # compound-INDEX topics (purpose destinations, location adjuncts) are retrieval keys,
    # not multi-event markers — a single event keeps its conflict resolution coverage
    if event_is_future(event) or _event_compound_topics_core(event):'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
# 2. full removal must clean compound keys: the event surface is indexed under extra topics
#    (chains/purpose destinations/locations) — without this a retracted/cancelled event leaks
#    under the extra key and recall echoes a memory that was explicitly removed
old4='''    events.remove(event)
    if not events:
        experience_index.pop(topic, None)
    experience_index.get(EVENT_COUNT_KEY, {}).pop(event, None)'''
new4='''    events.remove(event)
    if not events:
        experience_index.pop(topic, None)
    for extra_topic in list(experience_index):
        if extra_topic.startswith("__") or extra_topic == topic:
            continue
        extra_events = experience_index[extra_topic]
        if isinstance(extra_events, list) and event in extra_events:
            extra_events.remove(event)
            if not extra_events:
                experience_index.pop(extra_topic, None)
    experience_index.get(EVENT_COUNT_KEY, {}).pop(event, None)'''
assert s.count(old4)==1
s=s.replace(old4,new4,1)
p.write_text(s)
print('patch1076c applied')
