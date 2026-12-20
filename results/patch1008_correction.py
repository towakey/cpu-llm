from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def purpose_movement_action_surface(adjunct, bare):
    purpose = re.search(r"(?:" + "|".join(PURPOSE_MASU_STEMS) + r")に$", adjunct or "")
    if purpose and re.fullmatch(MOVEMENT_VERB_FUTURE + r"(?:予定)?", bare or ""):
        return purpose.group(0) + bare
    return None


def future_object_event_action(topic, event):
'''
new='''def purpose_movement_action_surface(adjunct, bare):
    purpose = re.search(r"(?:" + "|".join(PURPOSE_MASU_STEMS) + r")に$", adjunct or "")
    if purpose and re.fullmatch(MOVEMENT_VERB_FUTURE + r"(?:予定)?", bare or ""):
        return purpose.group(0) + bare
    return None


def purpose_movement_correction_prefix(adjunct, action):
    purpose = re.search(r"(?:" + "|".join(PURPOSE_MASU_STEMS) + r")に$", adjunct or "")
    if purpose and action in MOVEMENT_PAST_ACTIONS + tuple(MOVEMENT_NEGATIVE_TO_POSITIVE):
        return purpose.group(0)
    return ""


def correction_action_with_purpose_prefix(rest, adjunct, event_action):
    purpose = purpose_movement_correction_prefix(adjunct, event_action)
    if not purpose:
        return rest
    _quantity, input_adjunct, _bare = split_event_action_quantity(rest)
    return rest if input_adjunct.endswith(purpose) else purpose + rest


def future_object_event_action(topic, event):
'''
assert s.count(old)==1
s=s.replace(old,new)
old='''    if object_parts and not bare_suru and correction_action_matches(rest, object_parts[1]):
        candidates.append(frame + topic + "を" + inherited_subject(object_parts[0]) + rest)
'''
new='''    if object_parts and not bare_suru and correction_action_matches(rest, object_parts[1]):
        inverse_action = correction_action_with_purpose_prefix(rest, object_parts[0], object_parts[1])
        candidates.append(frame + topic + "を" + inherited_subject(object_parts[0]) + inverse_action)
'''
assert s.count(old)==2
s=s.replace(old,new)
p.write_text(s)
print('patched')
