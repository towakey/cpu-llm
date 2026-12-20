from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def correction_action_with_purpose_prefix(rest, adjunct, event_action):
    purpose = purpose_movement_correction_prefix(adjunct, event_action)
    if not purpose:
        return rest
    _quantity, input_adjunct, _bare = split_event_action_quantity(rest)
    return rest if input_adjunct.endswith(purpose) else purpose + rest


def future_object_event_action(topic, event):
'''
new='''def correction_action_with_purpose_prefix(rest, adjunct, event_action):
    purpose = purpose_movement_correction_prefix(adjunct, event_action)
    if not purpose:
        return rest
    _quantity, input_adjunct, _bare = split_event_action_quantity(rest)
    return rest if input_adjunct.endswith(purpose) else purpose + rest


def purpose_movement_positive_input(text):
    return bool(re.fullmatch(r"(?:" + "|".join(PURPOSE_MASU_STEMS) + r")に" + MOVEMENT_VERB_PAST, text or ""))


def purpose_movement_negative_input(text):
    negative_actions = "|".join(sorted(MOVEMENT_NEGATIVE_TO_POSITIVE, key=len, reverse=True))
    return bool(re.fullmatch(r"(?:" + "|".join(PURPOSE_MASU_STEMS) + r")に(?:" + negative_actions + r")", text or ""))


def future_object_event_action(topic, event):
'''
assert s.count(old)==1
s=s.replace(old,new)
old='''    if not bare_suru and not bare_existence and not re.fullmatch(r"[^をはがにへで？\s、。]{1,20}(?:なかった|ませんでした)", rest):
        return None
'''
new='''    if not bare_suru and not bare_existence and not purpose_movement_negative_input(rest) and not re.fullmatch(r"[^をはがにへで？\s、。]{1,20}(?:なかった|ませんでした)", rest):
        return None
'''
assert s.count(old)==1
s=s.replace(old,new)
old='''    if not bare_suru and not particle_internal_verb and rest not in ("できた", "できました") and not re.fullmatch(r"[^をはがにへで？\s、。]{1,20}(?:た|んだ|いだ|ました)", rest):
        return None
'''
new='''    if not bare_suru and not particle_internal_verb and not purpose_movement_positive_input(rest) and rest not in ("できた", "できました") and not re.fullmatch(r"[^をはがにへで？\s、。]{1,20}(?:た|んだ|いだ|ました)", rest):
        return None
'''
assert s.count(old)==1
s=s.replace(old,new)
p.write_text(s)
print('patched')
