from pathlib import Path
path = Path('memory_server.py')
text = path.read_text()
old = '''                                elif "を" in event:
                                    event_topic = topic_for_event(event)
                                    object_action = future_object_event_action(event_topic, event) if event_topic else None
                                    if object_action not in (yn_verb, future_casual + "予定"):
                                        continue
'''
new = '''                                elif "を" in event:
                                    if not event.endswith((yn_verb, future_casual + "予定")):
                                        continue
                                    event_topic = topic_for_event(event)
                                    object_action = future_object_event_action(event_topic, event) if event_topic else None
                                    if object_action not in (yn_verb, future_casual + "予定"):
                                        continue
'''
assert text.count(old) == 1
path.write_text(text.replace(old, new))
print('patched')
