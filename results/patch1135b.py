from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# restructure: lift scan_bare computation out of the no-adjunct guard, adjunct scan independent
old='''            if scan_input_parts and scan_input_parts[1] and not scan_input_parts[0] and not split_event_action_quantity(scan_input_parts[1])[0]:
                _sq, _sa, scan_bare = split_event_action_quantity(scan_input_parts[1])'''
new='''            if scan_input_parts and scan_input_parts[1]:
                _sq, _sa, scan_bare = split_event_action_quantity(scan_input_parts[1])'''
assert s.count(old)==1
s=s.replace(old,new,1)
# gate the object scan itself on no-adjunct/no-quantity inside
old2='''                scan_obj_hits = []
                seen_events = set()'''
new2='''                scan_obj_hits = []
                seen_events = set()
                scan_obj_input_ok = not scan_input_parts[0] and not _sq'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
old3='''                        if cand_bare and scan_bare and cand_bare == scan_bare:
                            scan_obj_hits.append((scan_candidate, cand_obj))
                if len(scan_obj_hits) == 1:'''
new3='''                        if cand_bare and scan_bare and cand_bare == scan_bare:
                            scan_obj_hits.append((scan_candidate, cand_obj))
                if not scan_obj_input_ok:
                    scan_obj_hits = []
                if len(scan_obj_hits) == 1:'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('patch1135b applied')
