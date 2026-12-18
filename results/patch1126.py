from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    if DISCOURSE_WRITE_ADJACENT_EVENT:
        verb_object_write = parse_event_write(raw_rest)
        if verb_object_write and "を" in verb_object_write[1] and not event_is_negative(verb_object_write[1]):'''
new='''    if DISCOURSE_WRITE_ADJACENT_EVENT:
        verb_object_write = parse_event_write(raw_rest)
        if verb_object_write and "を" not in verb_object_write[1] and not event_is_negative(verb_object_write[1]):
            # intransitive pure time correction (`昨日走った` → `いや、おととい走った`): the
            # object-frame redate arm below is gated on `を` in both surfaces, so intransitive
            # restatements fell through to an independent write — the retracted date assertion
            # (`昨日`) survives beside the corrected one (correction-ack without effect, and
            # this time the duplicate even shares the bucket). rest-string equality modulo the
            # time prefix is frame-independent, mirroring the object arm exactly
            it_topic, it_event = verb_object_write
            it_adjacent = DISCOURSE_WRITE_ADJACENT_EVENT
            it_vo_time = event_time_prefix(it_event)
            if it_vo_time:
                it_adj_time = event_time_prefix(it_adjacent)
                if it_event[len(it_vo_time):] == it_adjacent[len(it_adj_time):] and it_vo_time != it_adj_time and len(stored_event_dates(it_adjacent)) == 1 and time_target_date(it_vo_time):
                    it_dates = sorted(event_date_counts(it_adjacent))
                    return "redate", topic_for_event(it_adjacent) or it_topic, it_adjacent, it_vo_time, it_dates[-1] if it_dates else None
        if verb_object_write and "を" in verb_object_write[1] and not event_is_negative(verb_object_write[1]):'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1126 applied')
