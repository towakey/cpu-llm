from pathlib import Path
path = Path('memory_server.py')
text = path.read_text()
old = '''def future_object_event_action(topic, event):
    rest = event[len(event_time_prefix(event)):]
    marker = topic + "を"
    if marker not in rest:
        return None
    return split_event_action_quantity(rest.rsplit(marker, 1)[1])[2]
'''
new = '''def future_object_event_action(topic, event):
    rest = event[len(event_time_prefix(event)):]
    for particle in ("を", "に", "へ"):
        marker = topic + particle
        if marker in rest:
            return split_event_action_quantity(rest.rsplit(marker, 1)[1])[2]
    return None
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''def casual_suru_future_polite_form(action):
    if action.endswith("する") and len(action) > 2:
        return action[:-len("する")] + "します"
    return None
'''
new = '''def casual_suru_future_polite_form(action):
    if action.endswith("する") and len(action) > 2:
        return action[:-len("する")] + "します"
    return None


GODAN_MASU_ENDINGS = {"う": "います", "く": "きます", "ぐ": "ぎます", "す": "します", "つ": "ちます", "ぬ": "にます", "ぶ": "びます", "む": "みます", "る": "ります"}
HONORIFIC_POLITE_FUTURE_FORMS = {"おっしゃる": "おっしゃいます", "いらっしゃる": "いらっしゃいます", "なさる": "なさいます", "くださる": "くださいます", "ござる": "ございます"}


def casual_future_polite_forms(action):
    forms = []
    suru = casual_suru_future_polite_form(action)
    if suru:
        forms.append(suru)
    honorific = HONORIFIC_POLITE_FUTURE_FORMS.get(action)
    if honorific:
        forms.append(honorific)
    elif action.endswith("来る"):
        forms.append(action[:-len("来る")] + "来ます")
    elif action.endswith("くる") and len(action) > 2:
        forms.append(action[:-len("くる")] + "きます")
    elif action.endswith("る"):
        stem = action[:-len("る")]
        forms.append(stem + "ます")
        forms.append(stem + "ります")
    else:
        ending = GODAN_MASU_ENDINGS.get(action[-1:] or "")
        if ending:
            forms.append(action[:-1] + ending)
    return tuple(dict.fromkeys(forms))
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''                            suru_polite = casual_suru_future_polite_form(yn_verb)
                            if polite_casual:
                                if not event.endswith((yn_verb, polite_casual + "予定")):
                                    continue
                            elif future_casuals or suru_polite:
                                if future_casuals:
                                    polite_surfaces = (yn_verb,)
                                    casual_forms = future_casuals
                                else:
                                    polite_surfaces = (suru_polite,)
                                    casual_forms = (yn_verb,)
'''
new = '''                            future_polites = casual_future_polite_forms(yn_verb)
                            if polite_casual:
                                if not event.endswith((yn_verb, polite_casual + "予定")):
                                    continue
                            elif future_casuals or future_polites:
                                if future_casuals:
                                    polite_surfaces = (yn_verb,)
                                    casual_forms = future_casuals
                                else:
                                    polite_surfaces = future_polites
                                    casual_forms = (yn_verb,)
'''
assert text.count(old) == 1
text = text.replace(old, new)
path.write_text(text)
print('patched')
