from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    query_parts = movement_intransitive_chain_parts(topic, query_event) or activity_intransitive_chain_parts(topic, query_event) or suru_intransitive_chain_parts(topic, query_event) or semantic_event_action_parts(topic, query_event)'''
new='''    # movement-clause entailment, same design as the object clause above: `昨日計測館に
    # 行って映画を見た` stores the destination visit in its first clause, so `昨日計測館に
    # 行った？` must not be denied — the surface verbatim-contains `計測館に行` and the echo
    # carries the chain context. the same assertive-ending guard applies: a stem continuing
    # into a roundtrip/movement auxiliary is a compound claim, not the plain visit
    movement_clause_query = re.fullmatch(r"(?P<dest>[^をにへ]{1,15})(?P<particle>に|へ)(?P<action>[^を、。]{1,12}(?:た|だ|ました))", query_event[len(event_time_prefix(query_event)):])
    if movement_clause_query:
        movement_stem = re.sub(r"(?:ました|た|だ)$", "", movement_clause_query.group("action"))
        movement_clause = movement_clause_query.group("dest") + movement_clause_query.group("particle") + movement_stem
        movement_pos = event.find(movement_clause) if movement_stem else -1
        movement_tail = event[movement_pos + len(movement_clause):] if movement_pos >= 0 else ""
        movement_compound = bool(re.match(r"(?:に|る|よう|て(?:こ|き|く)|で(?:こ|き))", movement_tail))
        if movement_stem and movement_pos >= 0 and not movement_compound:
            if not explicit_time:
                return True
            movement_time = event_time_prefix(query_event)
            movement_dates = time_target_dates(movement_time)
            if movement_dates:
                movement_stored = stored_event_dates(event)
                if movement_stored and movement_dates.intersection(movement_stored):
                    return True
            if event_time_prefix(event) == movement_time:
                return True
    query_parts = movement_intransitive_chain_parts(topic, query_event) or activity_intransitive_chain_parts(topic, query_event) or suru_intransitive_chain_parts(topic, query_event) or semantic_event_action_parts(topic, query_event)'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1089 applied')
