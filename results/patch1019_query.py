from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    teki_positive_forms = teki_negative_core_positive_forms(bare_input)
    if teki_positive_forms and bare_event not in teki_positive_forms:
        return False
'''
new='''    input_teki_positive_forms = teki_negative_core_positive_forms(bare_input)
    event_teki_positive_forms = teki_negative_core_positive_forms(bare_event)
    if input_teki_positive_forms and bare_event not in input_teki_positive_forms:
        return False
    if event_teki_positive_forms and bare_input not in event_teki_positive_forms:
        return False
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        if marker in rest:
            _quantity, adjunct, bare = split_event_action_quantity(rest.rsplit(marker, 1)[1])
            return purpose_movement_action_surface(adjunct, bare) or bare
'''
new='''        if marker in rest:
            _quantity, adjunct, bare = split_event_action_quantity(rest.rsplit(marker, 1)[1])
            # voiced te-ki compounds (`読んでくる予定`) split at the で boundary into a fake
            # adjunct + bare くる. the compound auxiliary is one action surface here — rejoin
            # only the closed sound-change endings, never ordinary place/method adjuncts
            if adjunct.endswith(("んで", "いで")) and bare.startswith(("くる", "きます")):
                adjunct, bare = "", adjunct + bare
            return purpose_movement_action_surface(adjunct, bare) or bare
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
