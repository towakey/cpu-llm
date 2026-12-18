from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                if not scan_obj_hits and scan_input_parts[0] and not split_event_action_quantity(scan_input_parts[1])[0]:'''
new='''                scan_input_qty = split_event_action_quantity(scan_input_parts[1])[0]
                if not scan_obj_hits and not scan_input_parts[0] and scan_input_qty and "回" not in scan_input_qty:
                    # quantity correction candidate scan (`いや、2時間映画を見た` after a
                    # cancellation sequence): same adjacency gap (scan 33-C). same object + same
                    # bare action + a DIFFERENT embedded quantity is unambiguous — rewrite the
                    # quantity inside the candidate's action segment. counts are excluded: their
                    # metadata lives in EVENT_COUNT_KEY and belongs to the count machinery
                    qty_scan_re = r"^((?:[0-9０-９一二三四五六七八九十]+(?:時間|分|メートル|センチ|m|cm))+)"
                    scan_qty_hits = []
                    seen_qty_events = set()
                    for scan_bucket_topic, scan_bucket in experience_index.items():
                        if scan_bucket_topic.startswith("__") or not isinstance(scan_bucket, list):
                            continue
                        for scan_candidate in scan_bucket:
                            if scan_candidate in seen_qty_events or event_is_negative(scan_candidate) or event_is_future(scan_candidate):
                                continue
                            seen_qty_events.add(scan_candidate)
                            cand_rest = scan_candidate[len(event_time_prefix(scan_candidate)):]
                            if cand_rest.count("を") != 1:
                                continue
                            cand_obj = cand_rest.split("を", 1)[0]
                            if re.search(r"[でにへをがは、。とて]", cand_obj) or cand_obj != scan_topic:
                                continue
                            cand_parts = object_event_action_parts(cand_obj, scan_candidate)
                            if not cand_parts or not cand_parts[1] or cand_parts[0]:
                                continue
                            cand_qty_parts = split_event_action_quantity(cand_parts[1])
                            if not cand_qty_parts[0] or "回" in cand_qty_parts[0]:
                                continue
                            if cand_qty_parts[2] and scan_bare and cand_qty_parts[2] == scan_bare and cand_qty_parts[0] != scan_input_qty:
                                scan_qty_hits.append((scan_candidate, cand_parts[1], cand_qty_parts[0]))
                    if len(scan_qty_hits) == 1:
                        scan_qty_event, scan_qty_action, scan_qty_old = scan_qty_hits[0]
                        scan_qty_new_rest = scan_qty_event[len(event_time_prefix(scan_qty_event)):].replace(scan_qty_old, scan_input_qty, 1)
                        scan_qty_new = event_time_prefix(scan_qty_event) + scan_qty_new_rest
                        scan_qty_dates = sorted(event_date_counts(scan_qty_event))
                        return "event_rewrite", scan_topic, scan_qty_event, scan_qty_new, scan_qty_dates[-1] if scan_qty_dates else None, None
                if not scan_obj_hits and scan_input_parts[0] and not split_event_action_quantity(scan_input_parts[1])[0]:'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1136 applied')
