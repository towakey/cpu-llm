from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    compounds = set(event_compound_topics(event))
    primary = next((topic for topic, events in experience_index.items() if not topic.startswith("__") and event in events and topic not in compounds), None)'''
new='''    compounds = set(event_compound_topics(event)) if event else set()
    primary = next((topic for topic, events in experience_index.items() if not topic.startswith("__") and event in events and topic not in compounds), None)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1076g applied')
