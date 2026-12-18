from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                if len(scan_obj_hits) == 1:
                    scan_obj_event, scan_obj_topic = scan_obj_hits[0]
                    scan_obj_dates = sorted(event_date_counts(scan_obj_event))
                    return "object_replace", scan_obj_topic, scan_obj_event, scan_topic, scan_obj_dates[-1] if scan_obj_dates else None'''
new='''                if len(scan_obj_hits) == 1:
                    scan_obj_event, scan_obj_topic = scan_obj_hits[0]
                    scan_obj_dates = sorted(event_date_counts(scan_obj_event))
                    return "object_replace", scan_obj_topic, scan_obj_event, scan_topic, scan_obj_dates[-1] if scan_obj_dates else None
                if not scan_obj_hits and scan_input_parts[0] and not split_event_action_quantity(scan_input_parts[1])[0]:
                    # adjunct correction candidate scan (`いや、父と映画を見た` after a cancellation
                    # sequence): same adjacency gap as the object scan — the input fully specifies
                    # object+action+adjunct, so exactly-one positive event with same object + same
                    # bare action + a DIFFERENT adjunct is unambiguous substitution evidence
                    scan_adj_hits = []
                    seen_adj_events = set()
                    for scan_bucket_topic, scan_bucket in experience_index.items():
                        if scan_bucket_topic.startswith("__") or not isinstance(scan_bucket, list):
                            continue
                        for scan_candidate in scan_bucket:
                            if scan_candidate in seen_adj_events or event_is_negative(scan_candidate) or event_is_future(scan_candidate):
                                continue
                            seen_adj_events.add(scan_candidate)
                            cand_rest = scan_candidate[len(event_time_prefix(scan_candidate)):]
                            if cand_rest.count("を") != 1:
                                continue
                            cand_obj = cand_rest.split("を", 1)[0]
                            if re.search(r"[でにへをがは、。とて]", cand_obj) or cand_obj != scan_topic:
                                continue
                            cand_parts = object_event_action_parts(cand_obj, scan_candidate)
                            if not cand_parts or not cand_parts[1]:
                                continue
                            _cq2, _ca2, cand_bare2 = split_event_action_quantity(cand_parts[1])
                            if cand_bare2 and scan_bare and cand_bare2 == scan_bare and cand_parts[0] != scan_input_parts[0]:
                                scan_adj_hits.append(scan_candidate)
                    if len(scan_adj_hits) == 1:
                        scan_adj_event = scan_adj_hits[0]
                        scan_adj_dates = sorted(event_date_counts(scan_adj_event))
                        return "adjunct_replace", scan_topic, scan_adj_event, scan_input_parts[0], scan_adj_dates[-1] if scan_adj_dates else None, event_time_prefix(scan_input_event)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1135 applied')
