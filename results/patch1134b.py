from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''            scan_input_parts = object_event_action_parts(scan_topic, scan_input_event)
            if scan_input_parts and scan_input_parts[1]:'''
new='''            scan_input_parts = object_event_action_parts(scan_topic, scan_input_event)
            # tight input shape: no adjunct and no quantity — quantified/adjuncted inputs belong
            # to the quantity/adjunct correction machinery, and letting the scan fire on them
            # steals their corrections (game1054 regression). candidates likewise exclude
            # multi-を chains — the chain correction arms own those (game1097/1098/1115) — and
            # communication-shaped events whose correction semantics are frame-specific
            if scan_input_parts and scan_input_parts[1] and not scan_input_parts[0] and not split_event_action_quantity(scan_input_parts[1])[0]:'''
assert s.count(old)==1
s=s.replace(old,new,1)
old2='''                        cand_rest = scan_candidate[len(event_time_prefix(scan_candidate)):]
                        if "を" not in cand_rest:
                            continue'''
new2='''                        cand_rest = scan_candidate[len(event_time_prefix(scan_candidate)):]
                        if "を" not in cand_rest or cand_rest.count("を") >= 2 or "ながら" in cand_rest or "ずに" in cand_rest or "ないで" in cand_rest:
                            continue'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patch1134b applied')
