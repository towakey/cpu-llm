from pathlib import Path
path = Path('memory_server.py')
text = path.read_text()
old = '''                        yn_matches = []
                        for event in yn_events:
'''
new = '''                        yn_matches = []
                        yn_event_topics = None
                        for event in yn_events:
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''                                    event_topic = topic_for_event(event)
                                    object_action = future_object_event_action(event_topic, event) if event_topic else None
                                    composite_action = event_topic + object_action if event_topic and object_action else None
'''
new = '''                                    if yn_event_topics is None:
                                        yn_event_topics = {
                                            indexed_event: indexed_topic
                                            for indexed_topic, indexed_events in experience_index.items()
                                            if not indexed_topic.startswith("__")
                                            for indexed_event in indexed_events
                                        }
                                    event_topic = yn_event_topics.get(event)
                                    object_action = future_object_event_action(event_topic, event) if event_topic else None
                                    composite_action = event_topic + object_action if event_topic and object_action else None
'''
assert text.count(old) == 1
text = text.replace(old, new)
path.write_text(text)
print('patched')
