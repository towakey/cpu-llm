from pathlib import Path
path = Path('memory_server.py')
text = path.read_text()
old = '''EVENT_DROP_WO_FUTURE_WRITE_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r"|[月火水木金土日]曜(?:日)?)[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?P<action>" + "|".join(sorted(EVENT_DROP_WO_FUTURE_ACTIONS, key=len, reverse=True)) + r")(?:よね|よ|ね|の)?。?$"
)


EVENT_SUBJECT_RE'''
new = '''EVENT_DROP_WO_FUTURE_WRITE_RE = re.compile(
    r"^(?:(?P<time>" + EVENT_TIME_PATTERN + r"|[月火水木金土日]曜(?:日)?)[、は]?)?"
    + EVENT_SUBJECT_PATTERN
    + EVENT_COMPANION_PATTERN
    + EVENT_PLACE_PATTERN
    + EVENT_COMPANION_AFTER_PATTERN
    + r"(?P<topic>[^をはがにへ？\s、。]{1,15}?)(?P<action>" + "|".join(sorted(EVENT_DROP_WO_FUTURE_ACTIONS, key=len, reverse=True)) + r")(?:よね|よ|ね|の)?。?$"
)

PURPOSE_MASU_STEMS = tuple(sorted({action[:-2] for action in EVENT_DROP_WO_FUTURE_ACTIONS if action.endswith("ます")}, key=len, reverse=True))
PURPOSE_LEXICAL_ACTIVITY_NOUNS = {"花見", "お花見", "月見", "お月見", "雪見"}


def split_purpose_movement_topic(topic):
    if topic in PURPOSE_LEXICAL_ACTIVITY_NOUNS:
        return None
    for stem in PURPOSE_MASU_STEMS:
        if not topic.endswith(stem):
            continue
        object_topic = topic[:-len(stem)]
        if not object_topic:
            continue
        # one-kanji object+one-mora stem activities (`花見`) are lexical nouns, not object splits
        if len(object_topic) == 1 and len(stem) == 1:
            continue
        return object_topic, stem
    return None


EVENT_SUBJECT_RE'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''        quantity = movement.groupdict().get("quantity") or ""
        event = canonical_time_word(movement.group("time") or "") + event_adjunct_from_match(movement) + quantity + topic + movement.group("particle") + movement.group("action")
        return topic, event
'''
new = '''        quantity = movement.groupdict().get("quantity") or ""
        purpose_split = split_purpose_movement_topic(topic) if movement.group("particle") == "に" else None
        if purpose_split:
            object_topic, purpose_stem = purpose_split
            object_topic = canonical_event_topic(object_topic)
            if object_topic is not None:
                event = canonical_time_word(movement.group("time") or "") + event_adjunct_from_match(movement) + quantity + object_topic + "を" + purpose_stem + "に" + movement.group("action")
                return object_topic, event
        event = canonical_time_word(movement.group("time") or "") + event_adjunct_from_match(movement) + quantity + topic + movement.group("particle") + movement.group("action")
        return topic, event
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''    quantity = match.groupdict().get("quantity") or ""
    event = canonical_time_word(match.group("time") or "", future=True) + event_adjunct_from_match(match) + quantity + topic + match.group("particle") + action
    return topic, event
'''
new = '''    quantity = match.groupdict().get("quantity") or ""
    purpose_split = split_purpose_movement_topic(topic) if match.group("particle") == "に" else None
    if purpose_split:
        object_topic, purpose_stem = purpose_split
        object_topic = canonical_event_topic(object_topic)
        if object_topic is not None:
            event = canonical_time_word(match.group("time") or "", future=True) + event_adjunct_from_match(match) + quantity + object_topic + "を" + purpose_stem + "に" + action
            return object_topic, event
    event = canonical_time_word(match.group("time") or "", future=True) + event_adjunct_from_match(match) + quantity + topic + match.group("particle") + action
    return topic, event
'''
assert text.count(old) == 1
text = text.replace(old, new)
path.write_text(text)
print('patched')
