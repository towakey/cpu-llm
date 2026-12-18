from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                    if zz_target and zz_input and zz_target.group(2) == zz_input.group(2) and zz_target.group(1) != zz_input.group(1):
                        if zz_adj_rest[zz_target.end():] == vo_event[zz_input.end():]:
                            zz_new_rest = zz_input.group(1) + zz_adj_rest[len(zz_target.group(1)):]
                            zz_new = event_time_prefix(adjacent) + zz_new_rest
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            return "event_rewrite", topic_for_event(adjacent) or "", adjacent, zz_new, target_date, None'''
new='''                    if zz_target and zz_input and zz_target.group(2) == zz_input.group(2) and zz_target.group(1) != zz_input.group(1):
                        if zz_adj_rest[zz_target.end():] == vo_event[zz_input.end():]:
                            zz_new_rest = zz_input.group(1) + zz_adj_rest[len(zz_target.group(1)):]
                            zz_new = event_time_prefix(adjacent) + zz_new_rest
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            return "event_rewrite", topic_for_event(adjacent) or "", adjacent, zz_new, target_date, None
                    # zuni main-clause adjunct correction (`昨日映画を見ずに寝た` → `いや、母と映画を
                    # 見ずに寝た`): same negated object+verb+action, different zmainadj — the tails
                    # differ so the object arm above no-ops, and the input fell to an independent
                    # write with the retracted memory alive. reparse both canonical surfaces with
                    # the zuni frame and substitute the adjunct slot when everything else matches
                    if zz_target and zz_input and zz_target.group(1) == zz_input.group(1) and zz_target.group(2) == zz_input.group(2):
                        zz_adj_full = EVENT_ZUNI_CHAIN_RE.fullmatch(zz_adj_rest)
                        zz_in_full = EVENT_ZUNI_CHAIN_RE.fullmatch(vo_event)
                        if zz_adj_full and zz_in_full:
                            same_core = zz_adj_full.group("negobj") == zz_in_full.group("negobj") and zz_adj_full.group("stem") == zz_in_full.group("stem") and zz_adj_full.group("action") == zz_in_full.group("action")
                            adjunct_differs = (zz_adj_full.group("zmainadj") or "") != (zz_in_full.group("zmainadj") or "")
                            if same_core and adjunct_differs and zz_in_full.group("zmainadj"):
                                zz_new_rest = zz_in_full.group("negobj") + "を" + zz_in_full.group("stem") + "ずに" + zz_in_full.group("zmainadj") + zz_in_full.group("action")
                                zz_new = event_time_prefix(adjacent) + zz_new_rest
                                dates = sorted(event_date_counts(adjacent))
                                target_date = dates[-1] if dates else None
                                return "event_rewrite", topic_for_event(adjacent) or "", adjacent, zz_new, target_date, None'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1122 applied')
