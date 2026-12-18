from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                        cl_adj_matches = list(re.finditer(r"(?:^|[てで]|[ただ]り)(" + re.escape(vo_topic) + r")を((?:" + adjslot_re + r")+)" + re.escape(cstem_adj) + r"(?=[てでただ])", chain_rest_adj))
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
new='''                        cl_adj_matches = list(re.finditer(r"(?:^|[てで]|[ただ]り)(" + re.escape(vo_topic) + r")を((?:" + adjslot_re + r")+)" + re.escape(cstem_adj) + r"(?=[てでただ])", chain_rest_adj))
                        cl_adj_matches = [m for m in cl_adj_matches if m.group(2) != vo_parts[0]]
                        if len(cl_adj_matches) == 1 and not re.search(qty_check, vo_parts[0]):
                            cam = cl_adj_matches[0]
                            if not re.search(qty_check, cam.group(2)):
                                chain_adj_new_rest = chain_rest_adj[:cam.start(2)] + vo_parts[0] + chain_rest_adj[cam.end(2):]
                                chain_adj_new = event_time_prefix(adjacent) + chain_adj_new_rest
                                dates = sorted(event_date_counts(adjacent))
                                target_date = dates[-1] if dates else None
                                rekey_adj = vo_topic if cam.start(1) == 0 else None
                                return "event_rewrite", topic_for_event(adjacent) or "", adjacent, chain_adj_new, target_date, rekey_adj
                        # second-clause adjuncts are NOT canonicalized post-を at write time —
                        # `見て母と本を読んだ` keeps the adjunct before the object. match the
                        # pre-object shape too or every second-clause adjunct correction falls
                        # through to the independent-write corruption the post-を arm prevents
                        pre_adj_matches = list(re.finditer(r"(?:^|[てで]|[ただ]り)((?:" + adjslot_re + r")+)(" + re.escape(vo_topic) + r")を" + re.escape(cstem_adj) + r"(?=[てでただ])", chain_rest_adj))
                        pre_adj_matches = [m for m in pre_adj_matches if m.group(2) != vo_parts[0]]
                        if len(pre_adj_matches) == 1 and not re.search(qty_check, vo_parts[0]):
                            pam = pre_adj_matches[0]
                            if not re.search(qty_check, pam.group(2)):
                                chain_adj_new_rest = chain_rest_adj[:pam.start(2)] + vo_parts[0] + chain_rest_adj[pam.end(2):]
                                chain_adj_new = event_time_prefix(adjacent) + chain_adj_new_rest
                                dates = sorted(event_date_counts(adjacent))
                                target_date = dates[-1] if dates else None
                                return "event_rewrite", topic_for_event(adjacent) or "", adjacent, chain_adj_new, target_date, None'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1113b applied')
