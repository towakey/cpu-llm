from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
anchor='''                            return "adjunct_replace", topic_for_event(adjacent), adjacent, vo_parts[0] + vo_qty, target_date, event_time_prefix(vo_event)'''
assert s.count(anchor)==1
insert='''                            return "adjunct_replace", topic_for_event(adjacent), adjacent, vo_parts[0] + vo_qty, target_date, event_time_prefix(vo_event)
                # chain adjunct correction (`いや、父と映画を見た` on `映画を母と見て本を読んだ`):
                # the input object equals a chain clause object with a stem-equivalent action
                # but a different adjunct — the plain action comparison never matches the
                # te-form chain, so the correction fell to an independent write with the chain
                # original alive (correction-ack without effect). same stem-bridging as the
                # object path; both adjuncts must be explicit and quantity-free, mirroring
                # adjunct_replace. input time is out of scope (rest-string redates own it)
                if vo_parts and vo_parts[0] and vo_parts[1] and not event_time_prefix(vo_event) and not event_is_negative(adjacent) and not event_is_negative(vo_event):
                    chain_rest_adj = adjacent[len(event_time_prefix(adjacent)):]
                    if "ながら" not in chain_rest_adj and "ずに" not in chain_rest_adj:
                        qty_check = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|本|枚|人)"
                        cstem_adj = re.sub(r"(?:ました|た|だ)$", "", vo_parts[1])
                        adjslot_re = r"(?:[^をはがにへでとて、。]{1,10}(?:に|で|と|へ))"
                        cl_adj_matches = list(re.finditer(r"(?:^|[てで]|[ただ]り)(" + re.escape(vo_topic) + r")を((?:" + adjslot_re + r")+)" + re.escape(cstem_adj) + r"(?=[てでただ])", chain_rest_adj))
                        cl_adj_matches = [m for m in cl_adj_matches if m.group(2) != vo_parts[0]]
                        if len(cl_adj_matches) == 1 and not re.search(qty_check, vo_parts[0]):
                            cam = cl_adj_matches[0]
                            if not re.search(qty_check, cam.group(2)):
                                chain_adj_new_rest = chain_rest_adj[:cam.start(2)] + vo_parts[0] + chain_rest_adj[cam.end(2):]
                                chain_adj_new = event_time_prefix(adjacent) + chain_adj_new_rest
                                dates = sorted(event_date_counts(adjacent))
                                target_date = dates[-1] if dates else None
                                rekey_adj = vo_topic if cam.start(1) == 0 else None
                                return "event_rewrite", topic_for_event(adjacent) or "", adjacent, chain_adj_new, target_date, rekey_adj'''
s=s.replace(anchor,insert,1)
p.write_text(s)
print('patch1113 applied')
