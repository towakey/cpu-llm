from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                        # a correction input carrying its own time prefix (`いや、おととい父に…`)
                        # restates the date too — the rewrite honors it and rebuilds the date
                        # metadata exactly like a redate correction
                        return "adjunct_replace", topic_for_event(adjacent), adjacent, vo_parts[0], target_date, event_time_prefix(vo_event)'''
new='''                        # a correction input carrying its own time prefix (`いや、おととい父に…`)
                        # restates the date too — the rewrite honors it and rebuilds the date
                        # metadata exactly like a redate correction
                        return "adjunct_replace", topic_for_event(adjacent), adjacent, vo_parts[0], target_date, event_time_prefix(vo_event)
        if not verb_object_write:
            # objectless adjunct correction (`いや、家で見た` after `昨日計測館で映画を見た`):
            # the fragment drops the object entirely — as a standalone write it would be a
            # mangled objectless event keyed under a fake stem topic, and the correction
            # target would survive. the fragment is adjunct+action; when the action matches
            # the adjacent event's, the object (and time) is inherited from the target
            adjacent = DISCOURSE_WRITE_ADJACENT_EVENT
            fragment = re.fullmatch(r"(?P<adjunct>(?:[^をはがにへと、。]{1,10}(?:に|で|と|へ))+)(?P<action>[^をはがにへでと、。]{1,15}(?:た|だ|ました))(?:よね|よ|ね|の)?。?", raw_rest)
            if fragment and "を" in adjacent and not event_is_negative(adjacent):
                frag_time = event_time_prefix(fragment.group("adjunct") + fragment.group("action"))
                if not frag_time:
                    adj_parts = object_event_action_parts(topic_for_event(adjacent) or "", adjacent)
                    quantity_re = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|本|枚|人)"
                    if adj_parts and adj_parts[1] and adj_parts[1] == fragment.group("action") and adj_parts[0] != fragment.group("adjunct"):
                        if not re.search(quantity_re, adj_parts[0]) and not re.search(quantity_re, fragment.group("adjunct")):
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            return "adjunct_replace", topic_for_event(adjacent), adjacent, fragment.group("adjunct"), target_date, ""'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1093 applied')
