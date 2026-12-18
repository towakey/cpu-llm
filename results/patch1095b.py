from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                else:
                    _, topic, event, target_date = event_correction
                    delete_experience_event(topic, event, target_date)
                try:
                    if new_event:'''
new='''                elif kind == "noop":
                    # exact restatement correction — nothing was corrected and nothing changes;
                    # the ack below stays truthful because no memory claim is made or retracted
                    pass
                else:
                    _, topic, event, target_date = event_correction
                    delete_experience_event(topic, event, target_date)
                try:
                    if new_event:'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1095b applied')
