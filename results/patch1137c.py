from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                if not scan_obj_hits and scan_bare:
                    # positive clause restatement (`いや、映画を見た` when memory already asserts'''
new='''                # bare inputs only: a quantified or adjuncted input is never a pure restatement —
                # the quantity/adjunct correction machinery owns those, and the stem-prefix match
                # otherwise noop-steals their corrections (game1132/1133/1113/1054 regression)
                if not scan_obj_hits and scan_bare and not scan_input_parts[0] and not split_event_action_quantity(scan_input_parts[1])[0]:
                    # positive clause restatement (`いや、映画を見た` when memory already asserts'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1137c applied')
