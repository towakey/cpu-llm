from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''            if "を" in adjacent and vo_topic != topic_for_event(adjacent):
                adj_parts = object_event_action_parts(topic_for_event(adjacent) or "", adjacent)
                vo_parts = object_event_action_parts(vo_topic, vo_event)
                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1]:
                    dates = sorted(event_date_counts(adjacent))
                    target_date = dates[-1] if dates else None
                    return "object_replace", topic_for_event(adjacent), adjacent, vo_topic, target_date'''
new='''            if "を" in adjacent and vo_topic != topic_for_event(adjacent):
                adj_parts = object_event_action_parts(topic_for_event(adjacent) or "", adjacent)
                vo_parts = object_event_action_parts(vo_topic, vo_event)
                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1]:
                    dates = sorted(event_date_counts(adjacent))
                    target_date = dates[-1] if dates else None
                    return "object_replace", topic_for_event(adjacent), adjacent, vo_topic, target_date
                # chain object correction (`昨日映画を見て本を読んだ` → `いや、雑誌を読んだ`):
                # the standard path never fires — the chain surface doesn't parse into one
                # object/action pair, so the correction falls to an independent write while the
                # retracted clause lives on (correction-ack without effect). when exactly one
                # clause in the chain carries the correction's action, substituting the object
                # inside that clause is unambiguous and the rewrite stays verbatim-truthful
                if vo_parts and vo_parts[1] and not event_is_negative(adjacent) and not event_is_negative(vo_event) and not event_time_prefix(vo_event):
                    chain_rest = adjacent[len(event_time_prefix(adjacent)):]
                    action_esc = re.escape(vo_parts[1])
                    clause_matches = list(re.finditer(r"([^をはがにへでとて、。]{1,15})を" + action_esc, chain_rest))
                    if len(clause_matches) == 1 and clause_matches[0].group(1) != vo_topic:
                        cm = clause_matches[0]
                        chain_new_rest = chain_rest[:cm.start(1)] + vo_topic + chain_rest[cm.end(1):]
                        chain_new = event_time_prefix(adjacent) + chain_new_rest
                        dates = sorted(event_date_counts(adjacent))
                        target_date = dates[-1] if dates else None
                        return "event_rewrite", topic_for_event(adjacent) or "", adjacent, chain_new, target_date'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1097 applied')
