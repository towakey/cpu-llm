from pathlib import Path
path = Path('memory_server.py')
text = path.read_text()
old = '''def polite_future_casual_form(action):
    casual = polite_future_to_casual().get(action)
    if casual:
        return casual
    if action.endswith("します"):
        noun = action[:-len("します")]
        if noun in SURU_FUTURE_NOUNS:
            return noun + "する"
    return None
'''
new = '''def polite_future_casual_form(action):
    casual = polite_future_to_casual().get(action)
    if casual:
        return casual
    if action.endswith("します"):
        noun = action[:-len("します")]
        if noun in SURU_FUTURE_NOUNS:
            return noun + "する"
    return None


def casual_suru_future_polite_form(action):
    if action.endswith("する") and action[:-len("する")] in SURU_FUTURE_NOUNS:
        return action[:-len("する")] + "します"
    return None
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''                            elif future_casual:
                                if yn_object:
                                    object_action = future_object_event_action(yn_object, event)
                                    if object_action not in (yn_verb, future_casual + "予定"):
                                        continue
                                elif "を" in event:
                                    if not event.endswith((yn_verb, future_casual + "予定")):
                                        continue
                                    event_topic = topic_for_event(event)
                                    object_action = future_object_event_action(event_topic, event) if event_topic else None
                                    if object_action not in (yn_verb, future_casual + "予定"):
                                        continue
                                elif not event.endswith((yn_verb, future_casual + "予定")):
                                    continue
'''
new = '''                            suru_polite = casual_suru_future_polite_form(yn_verb)
                            elif future_casual or suru_polite:
                                polite_surface = yn_verb if future_casual else suru_polite
                                casual_surface = future_casual or yn_verb
                                if yn_object:
                                    object_action = future_object_event_action(yn_object, event)
                                    if object_action not in (polite_surface, casual_surface + "予定"):
                                        continue
                                elif "を" in event:
                                    if not event.endswith((polite_surface, casual_surface + "予定")):
                                        continue
                                    event_topic = topic_for_event(event)
                                    object_action = future_object_event_action(event_topic, event) if event_topic else None
                                    if object_action not in (polite_surface, casual_surface + "予定"):
                                        continue
                                elif not event.endswith((polite_surface, casual_surface + "予定")):
                                    continue
'''
assert text.count(old) == 1
text = text.replace(old, new)
path.write_text(text)
print('patched')
