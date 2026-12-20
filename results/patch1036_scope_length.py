from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                    and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(input_quantity)
                    and ACTION_QUANTITY_CORRECTION_FULL_RE.fullmatch(old_quantity)
                ):
                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
    replacement = EVENT_REPLACEMENT_RE.fullmatch(rest)
'''
new='''                    and LENGTH_QUANTITY_FULL_RE.fullmatch(input_quantity)
                    and LENGTH_QUANTITY_FULL_RE.fullmatch(old_quantity)
                ):
                    new_event = duration_replaced_event_text(topic, old_event, input_quantity)
                    if new_event and new_event != old_event:
                        return "event_rewrite", topic, old_event, new_event, target_date
    replacement = EVENT_REPLACEMENT_RE.fullmatch(rest)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('suru correction scoped to length')
