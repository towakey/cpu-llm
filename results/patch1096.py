from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1] and adj_parts[0] != vo_parts[0]:
                    quantity_re = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|本|枚|人)"
                    if adj_parts[0] and vo_parts[0] and not re.search(quantity_re, adj_parts[0]) and not re.search(quantity_re, vo_parts[0]):
                        dates = sorted(event_date_counts(adjacent))
                        target_date = dates[-1] if dates else None
                        # a correction input carrying its own time prefix (`いや、おととい父に…`)
                        # restates the date too — the rewrite honors it and rebuilds the date
                        # metadata exactly like a redate correction
                        return "adjunct_replace", topic_for_event(adjacent), adjacent, vo_parts[0], target_date, event_time_prefix(vo_event)'''
new='''                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1] and adj_parts[0] != vo_parts[0]:
                    quantity_re = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|本|枚|人)"
                    if adj_parts[0] and vo_parts[0] and not re.search(quantity_re, adj_parts[0]) and not re.search(quantity_re, vo_parts[0]):
                        dates = sorted(event_date_counts(adjacent))
                        target_date = dates[-1] if dates else None
                        # a correction input carrying its own time prefix (`いや、おととい父に…`)
                        # restates the date too — the rewrite honors it and rebuilds the date
                        # metadata exactly like a redate correction
                        return "adjunct_replace", topic_for_event(adjacent), adjacent, vo_parts[0], target_date, event_time_prefix(vo_event)
                # quantity+adjunct simultaneous correction (`いや、3時間家で映画を見た`): the
                # canonical surface carries the quantity inside the action segment, so the
                # plain action comparison never matches. compare base actions modulo a leading
                # duration/length quantity and rewrite adjunct+quantity+base together.
                # counts (回) are excluded — their metadata lives in EVENT_COUNT_KEY and a
                # surface rewrite would leave it stale
                if adj_parts and vo_parts and adj_parts[1] and vo_parts[1] and adj_parts[0] != vo_parts[0]:
                    qty_action_re = r"^((?:[0-9０-９一二三四五六七八九十]+(?:時間|分|メートル|センチ|m|cm))+)"
                    adj_qty_m = re.match(qty_action_re, adj_parts[1])
                    vo_qty_m = re.match(qty_action_re, vo_parts[1])
                    adj_qty = adj_qty_m.group(1) if adj_qty_m else ""
                    vo_qty = vo_qty_m.group(1) if vo_qty_m else ""
                    adj_base = adj_parts[1][len(adj_qty):]
                    vo_base = vo_parts[1][len(vo_qty):]
                    if adj_base and adj_base == vo_base and adj_qty != vo_qty or (adj_base and adj_base == vo_base and adj_parts[0] != vo_parts[0]):
                        if "回" not in adj_qty + vo_qty and vo_parts[0]:
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            return "adjunct_replace", topic_for_event(adjacent), adjacent, vo_parts[0] + vo_qty, target_date, event_time_prefix(vo_event)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1096 applied')
