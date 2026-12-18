from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    chain_parts = chained_intransitive_action_parts(action)
    if chain_parts and chain_parts[3] and not transport_compound_chain_parts(chain_parts):
        chain_topic = chain_parts[0]
        if chain_topic != main_topic and chain_topic not in topics:
            topics.append(chain_topic)
    return topics'''
new='''    chain_parts = chained_intransitive_action_parts(action)
    if chain_parts and chain_parts[3] and not transport_compound_chain_parts(chain_parts):
        chain_topic = chain_parts[0]
        if chain_topic != main_topic and chain_topic not in topics:
            topics.append(chain_topic)
    # chain first-clause object: the extraction treats main_topic as the implicit primary and
    # never returns it, but rewrite-reindex (replace_experience_event_surface) re-derives every
    # extra key from here — a correction triggered from a later-clause bucket (`いや、本を読んだ`
    # on `映画を見て本を読まなかった`) dropped the surface from 映画 entirely, losing the chain's
    # other clause memory. the first-clause object is a truthful involvement key (the write
    # path indexes it), so include it whenever the surface is a multi-clause chain. と-bearing
    # mains are coordination/companion shapes already covered by the element/companion logic
    if (raw_topics or chain_parts) and main_topic and main_topic not in topics:
        if not re.search(r"[でにへをがは、。と]", main_topic):
            topics.append(main_topic)
    return topics'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1118b applied')
