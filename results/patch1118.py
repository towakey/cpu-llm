from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# helper before positive_correction_negative_candidate
old='''def positive_correction_negative_candidate(topic, positive_event, use_dates=True):'''
new='''def chain_inverse_recomposition(negative_event, positive_event):
    # inverse correction on a chain negative (`昨日映画を見て本を読まなかった` + `いや、本を読んだ`):
    # replace_negative's delete+write drops the chain's positive clauses with the negative
    # surface — data loss — while keeping the surface contradicts the correction. the truthful
    # effect is polarity-flipping ONLY the negative final clause in place, preserving every
    # other clause assertion. scope: the negative clause is final (te-chain/nagara main-clause
    # negatives); a leading negative clause (`見ないで…`) is unhandled
    negative_rest = negative_event[len(event_time_prefix(negative_event)):]
    positive_rest = positive_event[len(event_time_prefix(positive_event)):]
    positive_parts = object_event_action_parts(positive_rest.split("を", 1)[0], positive_rest) if "を" in positive_rest else None
    if not positive_parts or not positive_parts[1]:
        return None
    topic = positive_rest.split("を", 1)[0]
    negative_clause = re.search(re.escape(topic) + r"を([^を、。]{1,15})(なかった|ませんでした)$", negative_rest)
    if not negative_clause:
        return None
    head = negative_rest[:negative_clause.start()]
    if not re.search(r"(?:[てで]|ながら)$", head):
        return None
    if not correction_action_matches(positive_parts[1], negative_clause.group(1) + negative_clause.group(2)):
        return None
    return event_time_prefix(negative_event) + head + topic + "を" + positive_parts[0] + positive_parts[1]


def positive_correction_negative_candidate(topic, positive_event, use_dates=True):'''
assert s.count(old)==1
s=s.replace(old,new,1)
# intercept at construction sites: replace both non-explicit-time framed arm and explicit arm
old2='''        if negative_event:
            if explicit_time:
                target_date = time_target_date(event_time_prefix(probe_event))
                if target_date:
                    return replace_negative_correction(topic, negative_event, probe_event, target_date)'''
new2='''        if negative_event:
            recomposed = chain_inverse_recomposition(negative_event, probe_event)
            if recomposed:
                return "event_rewrite", topic, negative_event, recomposed, None
            if explicit_time:
                target_date = time_target_date(event_time_prefix(probe_event))
                if target_date:
                    return replace_negative_correction(topic, negative_event, probe_event, target_date)'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patch1118 applied')
