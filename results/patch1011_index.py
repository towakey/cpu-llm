from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def chained_intransitive_action_parts(action):
    for surface in CHAIN_INTRANSITIVE_ACTION_SURFACES:
        if not action.endswith(surface):
            continue
        prefix = action[:-len(surface)]
        connected = bool(CHAIN_INTRANSITIVE_CONNECTOR_RE.search(prefix))
        return CHAIN_INTRANSITIVE_ACTION_TOPICS[surface], surface, prefix, connected
    return None


MOVEMENT_TE_ACTIONS'''
new='''def chained_intransitive_action_parts(action):
    for surface in CHAIN_INTRANSITIVE_ACTION_SURFACES:
        if not action.endswith(surface):
            continue
        prefix = action[:-len(surface)]
        connected = bool(CHAIN_INTRANSITIVE_CONNECTOR_RE.search(prefix))
        return CHAIN_INTRANSITIVE_ACTION_TOPICS[surface], surface, prefix, connected
    return None


def transport_compound_chain_parts(parts):
    return bool(parts and parts[2] == "連れて" and parts[1] in ("行った", "行きました", "行かなかった", "行きませんでした"))


MOVEMENT_TE_ACTIONS'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''                transport_compound_negative = chain_parts[2] == "連れて" and chain_parts[1] in ("行かなかった", "行きませんでした")
'''
new='''                transport_compound_negative = transport_compound_chain_parts(chain_parts)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    chain_parts = chained_intransitive_action_parts(action)
    if chain_parts and chain_parts[3]:
        chain_topic = chain_parts[0]
'''
new='''    chain_parts = chained_intransitive_action_parts(action)
    if chain_parts and chain_parts[3] and not transport_compound_chain_parts(chain_parts):
        chain_topic = chain_parts[0]
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
