from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''            scan_input_parts = object_event_action_parts(scan_topic, scan_input_event)
            # tight input shape: no adjunct and no quantity — quantified/adjuncted inputs belong'''
new='''            if re.fullmatch(INCOMING_COMMUNICATION_CORE, scan_topic):
                scan_input_parts = None
            else:
                scan_input_parts = object_event_action_parts(scan_topic, scan_input_event)
            # tight input shape: no adjunct and no quantity — quantified/adjuncted inputs belong'''
assert s.count(old)==1
s=s.replace(old,new,1)
old2='''                        cand_obj = cand_rest.split("を", 1)[0]
                        cand_parts = object_event_action_parts(cand_obj, scan_candidate)'''
new2='''                        cand_obj = cand_rest.split("を", 1)[0]
                        # movement/transfer chain surfaces (`計測館に行って映画を見た`) carry a
                        # single を, so the chain-count guard misses them — but their object
                        # segment fuses the first clause (`計測館に行って映画`), and replacing the
                        # "object" would destroy the chain. a clean object is a bare noun: any
                        # particle or connective inside the segment means the surface belongs to
                        # the chain correction arms (game1097). communication events likewise
                        # have frame-specific correction semantics (game823/824)
                        if re.search(r"[でにへをがは、。とて]", cand_obj) or re.fullmatch(INCOMING_COMMUNICATION_CORE, cand_obj):
                            continue
                        cand_parts = object_event_action_parts(cand_obj, scan_candidate)'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patch1134c applied')
