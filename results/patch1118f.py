from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                            if not old_bucket:
                                experience_index.pop(topic, None)
                            experience_index.setdefault(rekey_target, []).append(new_event)
                            save_experience_index(experience_index)'''
new='''                            if not old_bucket:
                                experience_index.pop(topic, None)
                            rekey_bucket = experience_index.setdefault(rekey_target, [])
                            # the compound reindex may already have filed the surface under the
                            # rekey target (first-clause objects are extraction topics since
                            # #1118) — a blind append duplicates the surface in the bucket and
                            # the recall echo renders it twice (`昨日・昨日に…`)
                            if new_event not in rekey_bucket:
                                rekey_bucket.append(new_event)
                            save_experience_index(experience_index)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1118f applied')
