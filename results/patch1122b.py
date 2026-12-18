from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                    # zuni main-clause adjunct correction (`昨日映画を見ずに寝た` → `いや、母と映画を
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
new='''                    # zuni adjunct correction (`昨日映画を見ずに寝た` → `いや、母と映画を見ずに寝た`):
                    # the companion-first input does not reorder into zmainadj (two canonical
                    # shapes exist), so the simple object-anchored regexes above miss it and the
                    # input fell to an independent write with the retracted memory alive. reparse
                    # both surfaces with the zuni frame itself: same negated object+verb+action
                    # with any adjunct-slot difference is an unambiguous substitution, and the
                    # input's canonical surface IS the truthful corrected arrangement
                    zz_adj_full = EVENT_ZUNI_CHAIN_RE.fullmatch(zz_adj_rest)
                    zz_in_full = EVENT_ZUNI_CHAIN_RE.fullmatch(vo_event)
                    if zz_adj_full and zz_in_full:
                        zz_same_core = zz_adj_full.group("negobj") == zz_in_full.group("negobj") and zz_adj_full.group("stem") == zz_in_full.group("stem") and zz_adj_full.group("action") == zz_in_full.group("action")
                        zz_adjuncts_differ = any((zz_adj_full.group(slot) or "") != (zz_in_full.group(slot) or "") for slot in ("companion", "place", "companion_after", "zmainadj"))
                        if zz_same_core and zz_adjuncts_differ:
                            zz_new = event_time_prefix(adjacent) + vo_event
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            return "event_rewrite", topic_for_event(adjacent) or "", adjacent, zz_new, target_date, None'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1122b applied')
