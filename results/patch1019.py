from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        result[casual_negative] = positive_casual
        result[stem + "ませんでした"] = polite
'''
new='''        result[casual_negative] = positive_casual
        result[stem + "ませんでした"] = polite
        # directional te-ki negatives (`買ってこなかった`/`買ってきませんでした`) keep the
        # negative compound surface exactly: unlike the positive collapse, the negative does
        # NOT entail the plain negative (`買わなかった`). the positive side here is only the
        # structural surrogate for the write-frame reparse, so the core validated pair is enough
        if positive_casual == direct:
            teki_te = stem + "て"
        else:
            teki_ending = {"い": "って", "き": "いて", "ぎ": "いで", "し": "して", "ち": "って", "び": "んで", "み": "んで", "に": "んで", "り": "って"}.get(stem[-1:] or "")
            teki_te = stem[:-1] + teki_ending if teki_ending else ""
        if teki_te in EVENT_DROP_WO_TENEG_TE:
            result[teki_te + "こなかった"] = positive_casual
            result[teki_te + "きませんでした"] = polite
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''def correction_action_matches(input_action, event_action):
'''
new='''def teki_negative_core_positive_forms(action):
    # general object te-ki negatives (`買ってこなかった`) are exact compound claims, not
    # plain core negation: the positive collapse (`買ってきた`→`買った`) must not make the
    # negative look like a contradiction of `買った`. transport te-come is excluded because
    # it is lexicalized separately and keeps its own exact correction contract
    for negative_suffix, positive_suffix in (("こなかった", "きた"), ("きませんでした", "きました")):
        if action.endswith(negative_suffix):
            te = action[:-len(negative_suffix)]
            if te in EVENT_DROP_WO_TENEG_TE:
                return (te + "きた", te + "きました")
    return ()


def correction_action_matches(input_action, event_action):
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    input_quantity, input_adjunct, bare_input = split_event_action_quantity(input_action)
    event_quantity, event_adjunct, bare_event = split_event_action_quantity(event_action)
'''
new='''    input_quantity, input_adjunct, bare_input = split_event_action_quantity(input_action)
    event_quantity, event_adjunct, bare_event = split_event_action_quantity(event_action)
    teki_positive_forms = teki_negative_core_positive_forms(bare_input)
    if teki_positive_forms and bare_event not in teki_positive_forms:
        return False
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
