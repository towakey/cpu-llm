from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    negative_object = object_event_action_parts(topic, negative_event)
    if inverse_positive:'''
new='''    negative_object = object_event_action_parts(topic, negative_event)
    if inverse_positive:
        # mixed-polarity chain guard (`映画を見て本を読まなかった` + `いや、映画を見た`):
        # the surface asserts the input's event POSITIVELY in its first clause — nothing is
        # being contradicted. but the fragment arms below match the positive clause's fragment
        # (`映画を見て…` — first-char leniency) and the inverse "correction" then deleted the
        # whole chain: the negative clause's assertion (`本を読まなかった`) vanished with it —
        # data loss behind a restatement (scan 35-C). the negative clause of a chain is its
        # final one, so the inverse can only be truthful when the input object IS the final
        # clause's object — anything else is a restatement or a mismatch
        inverse_negative_rest = negative_event[len(event_time_prefix(negative_event)):]
        if inverse_negative_rest.count("を") >= 2:
            inverse_final_clause = re.search(r"([^をはがにへでとて、。]{1,15})を[^を、。]{1,15}(?:なかった|ませんでした)$", inverse_negative_rest)
            if inverse_final_clause and inverse_final_clause.group(1) != topic:
                return False'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1137 applied')
