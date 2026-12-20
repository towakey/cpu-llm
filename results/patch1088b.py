from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    if not explicit_time:
        clause_query = re.fullmatch(r"(?P<object>[^を]{1,30})を(?P<action>[^を、。]{1,15}(?:た|だ|ました))", query_event[len(event_time_prefix(query_event)):])
        if clause_query:
            clause_stem = re.sub(r"(?:ました|た|だ)$", "", clause_query.group("action"))
            if clause_stem and (clause_query.group("object") + "を" + clause_stem) in event:
                return True'''
new='''    clause_query = re.fullmatch(r"(?P<object>[^を]{1,30})を(?P<action>[^を、。]{1,15}(?:た|だ|ました))", query_event[len(event_time_prefix(query_event)):])
    if clause_query:
        clause_stem = re.sub(r"(?:ました|た|だ)$", "", clause_query.group("action"))
        if clause_stem and (clause_query.group("object") + "を" + clause_stem) in event:
            if not explicit_time:
                return True
            # explicit-time queries verify the date like the parts path: a chain surface
            # carries one time prefix for the whole utterance, so prefix equality or stored
            # date intersection is the same contract
            clause_time = event_time_prefix(query_event)
            clause_dates = time_target_dates(clause_time)
            if clause_dates:
                clause_stored = stored_event_dates(event)
                if clause_stored and clause_dates.intersection(clause_stored):
                    return True
            if event_time_prefix(event) == clause_time:
                return True'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1088b applied')
