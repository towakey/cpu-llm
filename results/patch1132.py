from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                    if len(clause_matches) == 1 and clause_matches[0].group(1) != vo_topic:
                        cm = clause_matches[0]
                        chain_new_rest = chain_rest[:cm.start(1)] + vo_topic + chain_rest[cm.end(1):]'''
new='''                    # chain quantity correction (`昨日映画を見て3時間本を読んだ` → `いや、2時間本を読んだ`):
                    # the object is unchanged so the object-correction arm never fires, and the
                    # input fell to an independent write beside the surviving chain — ack without
                    # effect (scan 29-A), the last correction-integrity gap in the chain space.
                    # same-object + same-stem + exactly-one-clause + a differing quantity is an
                    # unambiguous substitution: rewrite the quantity inside the clause, canonical
                    # post-object position regardless of where the chain carried it
                    vo_qparts = split_event_action_quantity(vo_parts[1])
                    if vo_qparts and vo_qparts[0] and vo_qparts[2] and not event_time_prefix(vo_event):
                        vo_qty_in, vo_bare_in = vo_qparts[0], vo_qparts[2]
                        qty_re = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|メートル|m|cm|センチ|個|枚|人)"
                        qstem = re.sub(r"(?:ました|た|だ)$", "", vo_bare_in)
                        qstem_esc = re.escape(qstem) if qstem else re.escape(vo_bare_in)
                        qty_clause_re = r"(?:^|[てで]|[ただ]り)(" + qty_re + r")?(" + re.escape(vo_topic) + r")を((?:" + qty_re + r")?)" + qstem_esc + r"(?=[てでただ])"
                        qty_matches = list(re.finditer(qty_clause_re, chain_rest))
                        qty_matches = [qm for qm in qty_matches if (qm.group(1) or qm.group(3) or "") != vo_qty_in]
                        if len(qty_matches) == 1 and (qty_matches[0].group(1) or qty_matches[0].group(3)):
                            qm = qty_matches[0]
                            qty_span_start = qm.start(1) if qm.group(1) else qm.start(2)
                            qty_new_clause = vo_topic + "を" + vo_qty_in + qstem
                            chain_new_rest = chain_rest[:qty_span_start] + qty_new_clause + chain_rest[qm.end():]
                            chain_new = event_time_prefix(adjacent) + chain_new_rest
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            return "event_rewrite", topic_for_event(adjacent) or "", adjacent, chain_new, target_date, None
                    if len(clause_matches) == 1 and clause_matches[0].group(1) != vo_topic:
                        cm = clause_matches[0]
                        chain_new_rest = chain_rest[:cm.start(1)] + vo_topic + chain_rest[cm.end(1):]'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1132 applied')
