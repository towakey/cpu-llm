from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''                                        yn_event_topics = {
                                            indexed_event: indexed_topic
                                            for indexed_topic, indexed_events in experience_index.items()
                                            if not indexed_topic.startswith("__")
                                            for indexed_event in indexed_events
                                        }'''
new='''                                        # the reverse map must resolve the PRIMARY topic: with
                                        # compound indexing an event sits under several keys and
                                        # a last-write-wins comprehension keys it under whichever
                                        # adjunct/location/companion bucket iterates last — the
                                        # action extraction then fails and the yes/no query denies
                                        # a plan that exists
                                        yn_event_topics = {
                                            indexed_event: topic_for_event(indexed_event) or indexed_topic
                                            for indexed_topic, indexed_events in experience_index.items()
                                            if not indexed_topic.startswith("__")
                                            for indexed_event in indexed_events
                                        }'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1078b applied')
