from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                        return "event_rewrite", topic_for_event(adjacent) or "", adjacent, chain_new, target_date'''
new='''                        # first-clause substitution changes the surface's PRIMARY object —
                        # replace_experience_event_surface only maintains compound keys, so
                        # without a rekey the corrected memory stays filed under the retracted
                        # object and every query on the new object denies it (write-ack lying
                        # from a correction). same extra-element pattern as token_rewrite
                        rekey = vo_topic if cm.start(1) == 0 else None
                        return "event_rewrite", topic_for_event(adjacent) or "", adjacent, chain_new, target_date, rekey'''
assert s.count(old)==1
s=s.replace(old,new,1)
old2='''                elif kind == "event_rewrite":
                    _, topic, event, new_event, _target_date = event_correction
                    replace_experience_event_surface(topic, event, new_event)'''
new2='''                elif kind == "event_rewrite":
                    rekey_target = event_correction[5] if len(event_correction) > 5 else None
                    _, topic, event, new_event, _target_date = event_correction[:5]
                    if replace_experience_event_surface(topic, event, new_event) and rekey_target and rekey_target != topic:
                        old_bucket = experience_index.get(topic, [])
                        if new_event in old_bucket:
                            old_bucket.remove(new_event)
                            if not old_bucket:
                                experience_index.pop(topic, None)
                            experience_index.setdefault(rekey_target, []).append(new_event)
                            save_experience_index(experience_index)'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patch1112b applied')
