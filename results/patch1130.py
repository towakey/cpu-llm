from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    if DISCOURSE_WRITE_ADJACENT_EVENT:
        verb_object_write = parse_event_write(raw_rest)
        if verb_object_write and "を" not in verb_object_write[1] and not event_is_negative(verb_object_write[1]):'''
new='''    # pure time correction candidate scan (`いや、おととい映画を見た`): the redate arms below
    # are adjacency-gated, but after a cancellation sequence the discourse target is the
    # negative write — corrections on the surviving positive remainder then fell through to
    # an independent write and the retracted date assertion survived beside it (scan 28-A/F,
    # correction-ack without effect). the input fully specifies object+action though: a
    # rest-string equality match modulo the time prefix inside the topic bucket is already
    # unambiguous evidence, and the exactly-one-candidate gate keeps it conservative. covers
    # both object and intransitive frames, subsuming the adjacent arms when they apply
    scan_write = parse_event_write(raw_rest)
    if scan_write and not event_is_negative(scan_write[1]):
        scan_topic, scan_input_event = scan_write
        scan_time = event_time_prefix(scan_input_event)
        if scan_time and time_target_date(scan_time):
            scan_rest = scan_input_event[len(scan_time):]
            scan_hits = []
            for scan_candidate in experience_index.get(scan_topic, []):
                scan_cand_prefix = event_time_prefix(scan_candidate)
                if scan_cand_prefix and scan_cand_prefix != scan_time and scan_candidate[len(scan_cand_prefix):] == scan_rest and not event_is_negative(scan_candidate):
                    scan_hits.append(scan_candidate)
            if len(scan_hits) == 1 and len(stored_event_dates(scan_hits[0])) == 1:
                scan_dates = sorted(event_date_counts(scan_hits[0]))
                return "redate", scan_topic, scan_hits[0], scan_time, scan_dates[-1] if scan_dates else None
    if DISCOURSE_WRITE_ADJACENT_EVENT:
        verb_object_write = parse_event_write(raw_rest)
        if verb_object_write and "を" not in verb_object_write[1] and not event_is_negative(verb_object_write[1]):'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1130 applied')
