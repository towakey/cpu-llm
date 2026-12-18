from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                    parsed_prev = parse_event_write(prev_content)
                    if not parsed_prev:
                        multi_prev = parse_event_write_multi(prev_content)
                        if multi_prev and len(multi_prev) == 1:
                            parsed_prev = multi_prev[0]'''
new='''                    parsed_prev = parse_event_write(prev_content)
                    if not parsed_prev:
                        multi_prev = parse_event_write_multi(prev_content)
                        if multi_prev:
                            # adjacency follows the LAST assertion in a multi-write —
                            # `昨日映画を見た！面白かった！` leaves the eval as the freshest
                            # memory, so a bare adjective correction on the next turn targets
                            # it. len==1 was a degenerate case that silently excluded every
                            # genuine multi-write from anaphora (write-ack lying adjacent)
                            for cand in reversed(multi_prev):
                                if cand[1] in experience_index.get(cand[0], []):
                                    parsed_prev = cand
                                    break'''
assert s.count(old)==1
s=s.replace(old,new,1)
old2='''                sm_parsed = parse_event_write(DISCOURSE_SM_PREV)
                if not sm_parsed:
                    sm_multi = parse_event_write_multi(DISCOURSE_SM_PREV)
                    if sm_multi and len(sm_multi) == 1:
                        sm_parsed = sm_multi[0]'''
new2='''                sm_parsed = parse_event_write(DISCOURSE_SM_PREV)
                if not sm_parsed:
                    sm_multi = parse_event_write_multi(DISCOURSE_SM_PREV)
                    if sm_multi:
                        for sm_cand in reversed(sm_multi):
                            if sm_cand[1] in experience_index.get(sm_cand[0], []):
                                sm_parsed = sm_cand
                                break'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patch1148 applied')
