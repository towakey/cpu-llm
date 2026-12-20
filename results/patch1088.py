from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    query_parts = movement_intransitive_chain_parts(topic, query_event) or activity_intransitive_chain_parts(topic, query_event) or suru_intransitive_chain_parts(topic, query_event) or semantic_event_action_parts(topic, query_event)'''
new='''    # chain-surface clause entailment (`昨日走りながら音楽を聞いた` stored, `昨日音楽を
    # 聞いた？` queried): the stored surface verbatim-contains the queried object+stem clause
    # — chain surfaces assert the object action as strongly as a standalone write, and the
    # echo answers with the full verbatim surface so the chain context stays visible. without
    # this every chain type (te/nagara/zuni/movement) denied plain queries for memories that
    # exist — the chain-wide write-ack lying gap. polarity/quantity mismatches stay visible on
    # the echoed surface, same design as the existing leniency family
    if not explicit_time:
        clause_query = re.fullmatch(r"(?P<object>[^を]{1,30})を(?P<action>[^を、。]{1,15}(?:た|だ|ました))", query_event[len(event_time_prefix(query_event)):])
        if clause_query:
            clause_stem = re.sub(r"(?:ました|た|だ)$", "", clause_query.group("action"))
            if clause_stem and (clause_query.group("object") + "を" + clause_stem) in event:
                return True
    query_parts = movement_intransitive_chain_parts(topic, query_event) or activity_intransitive_chain_parts(topic, query_event) or suru_intransitive_chain_parts(topic, query_event) or semantic_event_action_parts(topic, query_event)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1088 applied')
