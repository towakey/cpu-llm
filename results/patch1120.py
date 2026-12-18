from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1] and adj_parts[0] == vo_parts[0] and not event_time_prefix(vo_event):
                    # exact restatement correction (`いや、母に手紙を送った` after the same event):
                    # nothing is being corrected — the independent-write fallthrough stores a
                    # timeless duplicate of the same claim beside the dated original
                    return "noop", None, None, None, None'''
new='''                # zuni object correction (`昨日映画を見ずに寝た` → `いや、雑誌を見ずに寝た`):
                # both surfaces index under the main-clause topic 寝 with the zuni clause as
                # an adjunct, so every arm in this branch treats the input as a restatement
                # and the negated-object memory survives the correction (correction-ack
                # without effect). same zuni verb + same main-clause tail + a different zuni
                # object is an unambiguous substitution — rewrite in place. the zuni object
                # is a compound key, so the extraction reindex swaps the keys by itself
                if not event_time_prefix(vo_event):
                    zz_adj_rest = adjacent[len(event_time_prefix(adjacent)):]
                    zz_target = re.match(r"([^をはがにへでと、。]{1,15})を([^を、。]{1,10})ずに", zz_adj_rest)
                    zz_input = re.match(r"([^をはがにへでと、。]{1,15})を([^を、。]{1,10})ずに", vo_event)
                    if zz_target and zz_input and zz_target.group(2) == zz_input.group(2) and zz_target.group(1) != zz_input.group(1):
                        if zz_adj_rest[zz_target.end():] == vo_event[zz_input.end():]:
                            zz_new_rest = zz_input.group(1) + zz_adj_rest[len(zz_target.group(1)):]
                            zz_new = event_time_prefix(adjacent) + zz_new_rest
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            return "event_rewrite", topic_for_event(adjacent) or "", adjacent, zz_new, target_date, None
                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1] and adj_parts[0] == vo_parts[0] and not event_time_prefix(vo_event):
                    # exact restatement correction (`いや、母に手紙を送った` after the same event):
                    # nothing is being corrected — the independent-write fallthrough stores a
                    # timeless duplicate of the same claim beside the dated original
                    return "noop", None, None, None, None'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1120 applied')
