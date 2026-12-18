from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    if negative_object:
        positive_object = object_event_action_parts(topic, positive_event)
        if positive_object:'''
new='''    if negative_object:
        # multi-object chain surfaces (`映画を見て母と本を読んだ`) DO parse into an object/event
        # pair — a total misparse (adjunct `見て母と`, action `本を読んだ`) — and the single-event
        # comparison then rejects the match before the chain-fragment fallback is ever reached.
        # plain chains accidentally matched through their own misparse; adjunct chains cannot.
        # two or more を make the surface structurally not a single event — bypass the misparsed
        # comparison entirely and let the clause-fragment machinery below do the pairing
        positive_chain_rest = positive_event[len(event_time_prefix(positive_event)):]
        positive_object = None if positive_chain_rest.count("を") >= 2 else object_event_action_parts(topic, positive_event)
        if positive_object:'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1129c applied')
