from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                        if len(qty_same) == 1 and not qty_matches:
                            # same-quantity restatement — nothing is being corrected; the
                            # fallthrough would store a timeless duplicate of the clause
                            return "noop", None, None, None, None
                        if len(qty_matches) == 1 and (qty_matches[0].group(1) or qty_matches[0].group(3)):'''
new='''                        if len(qty_same) == 1 and not qty_matches:
                            # same-quantity restatement — nothing is being corrected; the
                            # fallthrough would store a timeless duplicate of the clause
                            return "noop", None, None, None, None
                        qty_bare_clause = [qm for qm in qty_matches if not qm.group(1) and not qm.group(3)]
                        if len(qty_bare_clause) == 1 and len(qty_matches) == 1:
                            # chain quantity addition (`映画を見て本を読んだ` → `いや、3時間本を読んだ`):
                            # the bare clause gains the quantity — same unambiguous single-clause
                            # evidence as the substitution, inserted at the canonical post-object
                            # position. the fallthrough stored a timeless independent write while
                            # the unquantified chain assertion survived (scan 30-D)
                            qm = qty_bare_clause[0]
                            qty_span_start = qm.start(2)
                            qty_new_clause = vo_topic + "を" + vo_qty_in + qstem
                            chain_new_rest = chain_rest[:qty_span_start] + qty_new_clause + chain_rest[qm.end():]
                            chain_new = event_time_prefix(adjacent) + chain_new_rest
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            return "event_rewrite", topic_for_event(adjacent) or "", adjacent, chain_new, target_date, None
                        if len(qty_matches) == 1 and (qty_matches[0].group(1) or qty_matches[0].group(3)):'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1133 applied')
