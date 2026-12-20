from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def future_object_event_action(topic, event):
    rest = event[len(event_time_prefix(event)):]
    for particle in ("を", "に", "へ"):
        marker = topic + particle
        if marker in rest:
            return split_event_action_quantity(rest.rsplit(marker, 1)[1])[2]
    return None
'''
new='''def purpose_movement_action_surface(adjunct, bare):
    purpose = re.search(r"(?:" + "|".join(PURPOSE_MASU_STEMS) + r")に$", adjunct or "")
    if purpose and re.fullmatch(MOVEMENT_VERB_FUTURE + r"(?:予定)?", bare or ""):
        return purpose.group(0) + bare
    return None


def future_object_event_action(topic, event):
    rest = event[len(event_time_prefix(event)):]
    for particle in ("を", "に", "へ"):
        marker = topic + particle
        if marker in rest:
            _quantity, adjunct, bare = split_event_action_quantity(rest.rsplit(marker, 1)[1])
            return purpose_movement_action_surface(adjunct, bare) or bare
    return None
'''
assert s.count(old)==1
p.write_text(s.replace(old,new))
print('patched')
