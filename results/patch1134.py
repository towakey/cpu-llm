from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''            if len(scan_hits) == 1 and len(stored_event_dates(scan_hits[0])) == 1:
                scan_dates = sorted(event_date_counts(scan_hits[0]))
                return "redate", scan_topic, scan_hits[0], scan_time, scan_dates[-1] if scan_dates else None'''
new='''            if len(scan_hits) == 1 and len(stored_event_dates(scan_hits[0])) == 1:
                scan_dates = sorted(event_date_counts(scan_hits[0]))
                return "redate", scan_topic, scan_hits[0], scan_time, scan_dates[-1] if scan_dates else None
        if not scan_time and "を" in scan_input_event:
            # object correction candidate scan (`いや、雑誌を見た` after a cancellation sequence):
            # object substitution is adjacency-gated like the redate was, so corrections on a
            # surviving remainder fell to independent writes — the retracted event alive beside
            # a timeless duplicate (scan 32-D). the input specifies the action completely, and
            # exactly-one positive object event carrying the same bare action with a DIFFERENT
            # object is the same unambiguous evidence as the object-correction arm's adjacency.
            # memory is scanned across topics — correction frequency is low and the buckets are
            # small, so the flat scan costs less than the write it prevents
            scan_input_parts = object_event_action_parts(scan_topic, scan_input_event)
            if scan_input_parts and scan_input_parts[1]:
                _sq, _sa, scan_bare = split_event_action_quantity(scan_input_parts[1])
                scan_obj_hits = []
                seen_events = set()
                for scan_bucket_topic, scan_bucket in experience_index.items():
                    if scan_bucket_topic.startswith("__") or not isinstance(scan_bucket, list):
                        continue
                    for scan_candidate in scan_bucket:
                        if scan_candidate in seen_events or scan_candidate == scan_input_event or event_is_negative(scan_candidate) or event_is_future(scan_candidate) or scan_candidate in scan_obj_hits:
                            continue
                        seen_events.add(scan_candidate)
                        cand_rest = scan_candidate[len(event_time_prefix(scan_candidate)):]
                        if "を" not in cand_rest:
                            continue
                        cand_obj = cand_rest.split("を", 1)[0]
                        cand_parts = object_event_action_parts(cand_obj, scan_candidate)
                        if not cand_parts or not cand_parts[1] or cand_obj == scan_topic:
                            continue
                        _cq, _ca, cand_bare = split_event_action_quantity(cand_parts[1])
                        if cand_bare and scan_bare and cand_bare == scan_bare:
                            scan_obj_hits.append((scan_candidate, cand_obj))
                if len(scan_obj_hits) == 1:
                    scan_obj_event, scan_obj_topic = scan_obj_hits[0]
                    scan_obj_dates = sorted(event_date_counts(scan_obj_event))
                    return "object_replace", scan_obj_topic, scan_obj_event, scan_topic, scan_obj_dates[-1] if scan_obj_dates else None'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1134 applied')
