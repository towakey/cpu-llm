from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    input_teki_positive_forms = teki_negative_core_positive_forms(bare_input)
    event_teki_positive_forms = teki_negative_core_positive_forms(bare_event)
    if input_teki_positive_forms and bare_event not in input_teki_positive_forms:
        return False
    if event_teki_positive_forms and bare_input not in event_teki_positive_forms:
        return False
'''
assert s.count(old)==1
s=s.replace(old,'',1)
old='''    if event_is_negative(event):
        # pass the full actions, not the pre-split bares: the splitter absorbs verb-internal
        # particles (`繋がる`) into the adjunct, leaving fragments (`らなかった`) that the
        # negative→positive normalization inside correction_action_matches cannot key on
        return correction_action_matches(query_parts[1], event_parts[1])
'''
new='''    if event_is_negative(event):
        # general object te-ki negatives are exact compound claims, not plain core negation.
        # unlike corrections (where the user's `いや` retracts the prior claim), a positive
        # query must not treat `買ってきませんでした` as evidence about bare `買った`
        event_teki_positive_forms = teki_negative_core_positive_forms(event_parts[1])
        if event_teki_positive_forms and query_bare not in event_teki_positive_forms:
            return False
        # pass the full actions, not the pre-split bares: the splitter absorbs verb-internal
        # particles (`繋がる`) into the adjunct, leaving fragments (`らなかった`) that the
        # negative→positive normalization inside correction_action_matches cannot key on
        return correction_action_matches(query_parts[1], event_parts[1])
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
