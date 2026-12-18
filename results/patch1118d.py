from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    if (raw_topics or chain_parts) and main_topic and main_topic not in topics:
        if not re.search(r"[でにへをがは、。と]", main_topic):
            topics.append(main_topic)'''
new='''    if (raw_topics or (chain_parts and chain_parts[3])) and main_topic and main_topic not in topics:
        if not re.search(r"[でにへをがは、。と]", main_topic):
            topics.append(main_topic)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1118d applied')
