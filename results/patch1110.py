from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                adj_parts = object_event_action_parts(topic_for_event(adjacent) or "", adjacent)
                vo_parts = object_event_action_parts(vo_topic, vo_event)
                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1] and adj_parts[0] == vo_parts[0] and not event_time_prefix(vo_event):'''
new='''                adj_parts = object_event_action_parts(topic_for_event(adjacent) or "", adjacent)
                vo_parts = object_event_action_parts(vo_topic, vo_event)
                # pure time correction restatement (`いや、おととい映画を見た` after
                # `昨日映画を見た`): surfaces identical modulo the time prefix — the fallthrough
                # stored the duplicate beside the contradicted original across EVERY frame
                # (correction-ack without effect). rest-string equality needs no parts parse,
                # so chain surfaces (`おととい映画を見て本を読んだ`) are covered by the same arm
                vo_time = event_time_prefix(vo_event)
                if vo_time:
                    vo_rest_surface = vo_event[len(vo_time):]
                    adj_time_prefix = event_time_prefix(adjacent)
                    adj_rest_surface = adjacent[len(adj_time_prefix):]
                    if vo_rest_surface == adj_rest_surface and vo_time != adj_time_prefix and len(stored_event_dates(adjacent)) == 1 and time_target_date(vo_time):
                        dates = sorted(event_date_counts(adjacent))
                        target_date = dates[-1] if dates else None
                        return "redate", topic_for_event(adjacent), adjacent, vo_time, target_date
                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1] and adj_parts[0] == vo_parts[0] and not event_time_prefix(vo_event):'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1110 applied')
