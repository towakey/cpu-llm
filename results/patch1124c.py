from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# helper returns objects too
old='''    if not re.search(r"(?:た|だ|ました)$", remaining):
        return None
    return prefix + remaining'''
new='''    if not re.search(r"(?:た|だ|ました)$", remaining):
        return None
    return prefix + remaining


def chain_cancel_remaining_objects(topic, event):
    # the clause objects left after the cancellation — the rekey target needs them because
    # replace_experience_event_surface only maintains compound keys: the rewritten surface
    # stays in the cancelled topic's bucket even though the cancelled object no longer
    # appears in it at all (misleading echo behind the old key)
    prefix = event_time_prefix(event)
    rest = event[len(prefix):] if prefix else event
    starts = []
    for m in re.finditer(r"[^をはがにへでとて、。]{1,15}を", rest):
        pos = m.start()
        if pos == 0 or rest[pos - 1] in "てで":
            starts.append((pos, m.end()))
    objects = []
    for start, obj_end in starts:
        obj = rest[start:obj_end - 1]
        if obj != topic:
            objects.append(obj)
    return objects'''
assert s.count(old)==1
s=s.replace(old,new,1)
old2='''                    remaining_surface = chain_cancel_remaining_surface(topic, event)
                    if remaining_surface:
                        replace_experience_event_surface(topic, event, remaining_surface)
                    else:'''
new2='''                    remaining_surface = chain_cancel_remaining_surface(topic, event)
                    if remaining_surface:
                        if replace_experience_event_surface(topic, event, remaining_surface):
                            cancel_leftovers = chain_cancel_remaining_objects(topic, event)
                            if topic not in remaining_surface and cancel_leftovers:
                                cancel_bucket = experience_index.get(topic, [])
                                if remaining_surface in cancel_bucket:
                                    cancel_bucket.remove(remaining_surface)
                                    if not cancel_bucket:
                                        experience_index.pop(topic, None)
                                    rekey_bucket = experience_index.setdefault(cancel_leftovers[0], [])
                                    if remaining_surface not in rekey_bucket:
                                        rekey_bucket.append(remaining_surface)
                                    save_experience_index(experience_index)
                    else:'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patch1124c applied')
