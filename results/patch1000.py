from pathlib import Path
path = Path('memory_server.py')
text = path.read_text()
old = '''def correction_input_action(match):
    return (match.groupdict().get("quantity") or "") + match.group("action")
'''
new = '''def future_object_event_action(topic, event):
    rest = event[len(event_time_prefix(event)):]
    marker = topic + "を"
    if marker not in rest:
        return None
    return split_event_action_quantity(rest.rsplit(marker, 1)[1])[2]


def correction_input_action(match):
    return (match.groupdict().get("quantity") or "") + match.group("action")
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''_POLITE_PAST_TO_CASUAL = None


def polite_past_to_casual():
'''
new = '''MASU_GODAN_DICTIONARY_ENDINGS = {"い": "う", "き": "く", "ぎ": "ぐ", "し": "す", "ち": "つ", "に": "ぬ", "び": "ぶ", "み": "む", "り": "る"}
_POLITE_FUTURE_TO_CASUAL = None


def polite_future_to_casual():
    # like polite_past_to_casual, but for dictionary-form plans: derive only pairs the
    # future/activity lexicons already contain, so unsupported masu-verbs stay honest-None
    global _POLITE_FUTURE_TO_CASUAL
    if _POLITE_FUTURE_TO_CASUAL is not None:
        return _POLITE_FUTURE_TO_CASUAL
    forms = set(EVENT_DROP_WO_FUTURE_ACTIONS)
    forms.update(EVENT_INTRANSITIVE_FUTURE_ACTION_TOPICS)
    for activity_forms in OBJECTLESS_ACTIVITY_VERBS.values():
        forms.update(activity_forms[2:4])
    result = dict(MOVEMENT_FUTURE_POLITE_TO_CASUAL)
    for polite in forms:
        if not polite.endswith("ます") or polite in result:
            continue
        stem = polite[:-len("ます")]
        candidates = []
        direct = stem + "る"
        if direct in forms:
            candidates.append(direct)
        godan_ending = MASU_GODAN_DICTIONARY_ENDINGS.get(stem[-1:] or "")
        if godan_ending:
            godan = stem[:-1] + godan_ending
            if godan in forms and godan not in candidates:
                candidates.append(godan)
        if len(candidates) == 1:
            result[polite] = candidates[0]
    _POLITE_FUTURE_TO_CASUAL = result
    return result


_POLITE_PAST_TO_CASUAL = None


def polite_past_to_casual():
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''def parse_future_yesno_plan_query(content):
    content = MOVEMENT_FUTURE_POLITE_QUERY_RE.sub(lambda match: match.group(1) + "？", content.strip())
    match = re.fullmatch(
'''
new = '''def parse_future_yesno_plan_query(content):
    content = MOVEMENT_FUTURE_POLITE_QUERY_RE.sub(lambda match: match.group(1) + "？", content.strip())
    polite_terminal = re.search(r"([^をはがにへ？\\s、。]{1,10}ます)か[?？]?$", content)
    if polite_terminal and polite_terminal.group(1) in polite_future_to_casual():
        content = re.sub(r"か[?？]?$", "？", content)
    match = re.fullmatch(
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''                            polite_casual = MOVEMENT_FUTURE_POLITE_TO_CASUAL.get(yn_verb)
                            if polite_casual:
                                if not event.endswith((yn_verb, polite_casual + "予定")):
                                    continue
                            elif yn_stem not in yn_flat:
                                continue
'''
new = '''                            polite_casual = MOVEMENT_FUTURE_POLITE_TO_CASUAL.get(yn_verb)
                            future_casual = polite_future_to_casual().get(yn_verb)
                            if polite_casual:
                                if not event.endswith((yn_verb, polite_casual + "予定")):
                                    continue
                            elif future_casual:
                                if yn_object:
                                    object_action = future_object_event_action(yn_object, event)
                                    if object_action not in (yn_verb, future_casual + "予定"):
                                        continue
                                elif not event.endswith((yn_verb, future_casual + "予定")):
                                    continue
                            elif yn_stem not in yn_flat:
                                continue
'''
assert text.count(old) == 1
text = text.replace(old, new)
path.write_text(text)
print('patched')
