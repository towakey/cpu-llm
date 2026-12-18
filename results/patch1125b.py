from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                            cancel_leftovers = chain_cancel_remaining_objects(topic, event)
                            if topic not in remaining_surface and cancel_leftovers:
                                cancel_bucket = experience_index.get(topic, [])
                                if remaining_surface in cancel_bucket:
                                    cancel_bucket.remove(remaining_surface)
                                    if not cancel_bucket:
                                        experience_index.pop(topic, None)
                                    rekey_bucket = experience_index.setdefault(cancel_leftovers[0], [])
                                    if remaining_surface not in rekey_bucket:
                                        rekey_bucket.append(remaining_surface)
                                    save_experience_index(experience_index)'''
new='''                            if topic not in remaining_surface:
                                # the rewritten remainder no longer involves the cancelled topic —
                                # rekey to the remainder's own primary, parsed properly: te-chain
                                # scanning only covers object clauses, so nagara remainders
                                # (`昨日走った` — stem-activity intransitive) stranded the surface
                                # in the cancelled bucket with every stem query denying it
                                cancel_rekey = None
                                parsed_remainder = parse_event_write(remaining_surface)
                                if parsed_remainder and parsed_remainder[1] == remaining_surface:
                                    cancel_rekey = parsed_remainder[0]
                                if not cancel_rekey:
                                    cancel_leftovers = chain_cancel_remaining_objects(topic, event)
                                    cancel_rekey = cancel_leftovers[0] if cancel_leftovers else None
                                if cancel_rekey:
                                    cancel_bucket = experience_index.get(topic, [])
                                    if remaining_surface in cancel_bucket:
                                        cancel_bucket.remove(remaining_surface)
                                        if not cancel_bucket:
                                            experience_index.pop(topic, None)
                                        rekey_bucket = experience_index.setdefault(cancel_rekey, [])
                                        if remaining_surface not in rekey_bucket:
                                            rekey_bucket.append(remaining_surface)
                                        save_experience_index(experience_index)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1125b applied')
