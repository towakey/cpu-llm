from pathlib import Path
path = Path('memory_server.py')
text = path.read_text()
old = '''                                elif "を" in event:
                                    if not event.endswith(accepted_surfaces):
                                        continue
                                    event_topic = topic_for_event(event)
                                    object_action = future_object_event_action(event_topic, event) if event_topic else None
                                    if object_action not in accepted_surfaces:
                                        continue
'''
new = '''                                elif "を" in event:
                                    if not event.endswith(accepted_surfaces) and not event.endswith(("する予定", "します")):
                                        continue
                                    event_topic = topic_for_event(event)
                                    object_action = future_object_event_action(event_topic, event) if event_topic else None
                                    composite_action = event_topic + object_action if event_topic and object_action else None
                                    if object_action not in accepted_surfaces and composite_action not in accepted_surfaces:
                                        continue
'''
assert text.count(old) == 1
path.write_text(text.replace(old, new))
print('patched')
