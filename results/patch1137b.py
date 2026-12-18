from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                if not scan_obj_input_ok:
                    scan_obj_hits = []
                if len(scan_obj_hits) == 1:'''
new='''                if not scan_obj_input_ok:
                    scan_obj_hits = []
                if not scan_obj_hits and scan_bare:
                    # positive clause restatement (`いや、映画を見た` when memory already asserts
                    # the event — bare or embedded in a chain): the independent-write fallthrough
                    # stores a timeless duplicate of something memory already knows (scan 35-C
                    # after the pairing guard). the input restates, it does not correct — noop.
                    # negative-ended fragments (`見なかった`) and zuni clauses are not positive
                    # assertions, so they can never count as restatement evidence
                    restate_stem = re.sub(r"(?:ました|た|だ)$", "", scan_bare)
                    for scan_bucket_topic, scan_bucket in experience_index.items():
                        if scan_bucket_topic.startswith("__") or not isinstance(scan_bucket, list):
                            continue
                        for scan_candidate in scan_bucket:
                            if event_is_negative(scan_candidate) and "を" not in scan_candidate:
                                continue
                            cand_rest = scan_candidate[len(event_time_prefix(scan_candidate)):]
                            restate_fragment = re.search(re.escape(scan_topic) + r"を([^を、。]{1,15})", cand_rest)
                            if restate_fragment:
                                frag = restate_fragment.group(1)
                                if restate_stem and frag.startswith(restate_stem) and not re.search(r"(なかった|ませんでした|ずに|ないで)", frag):
                                    return "noop", None, None, None, None
                if len(scan_obj_hits) == 1:'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1137b applied')
