from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    negative_suru = suru_frame_action_parts(topic, negative_event)
    if negative_suru:
        positive_suru = suru_frame_action_parts(topic, positive_event)
        if not positive_suru or not negative_positive_adjunct_match(negative_suru[0], positive_suru[0], strict_adjunct, inverse_positive, ignore_subject):
            return False
'''
new='''    negative_suru = suru_frame_action_parts(topic, negative_event)
    if negative_suru:
        positive_suru = suru_frame_action_parts(topic, positive_event)
        if not positive_suru:
            return False
        suru_adjunct_ok = negative_positive_adjunct_match(negative_suru[0], positive_suru[0], strict_adjunct, inverse_positive, ignore_subject)
        if inverse_positive and not suru_adjunct_ok:
            # suru quantity lives in the frame prefix (`昨日2時間確認しなかった`), so the raw
            # adjunct compare fails on quantity mismatch even though the positive correction
            # is exactly the inverse claim. compare quantity-stripped adjuncts instead;
            # a positive count/length quantity is not the inverse of a duration negative
            negative_quantity, negative_adjunct, negative_bare = split_event_action_quantity(negative_suru[0])
            positive_quantity, positive_adjunct, positive_bare = split_event_action_quantity(positive_suru[0])
            if negative_quantity and TIME_DURATION_QUANTITY_FULL_RE.fullmatch(negative_quantity):
                if positive_quantity and not TIME_DURATION_QUANTITY_FULL_RE.fullmatch(positive_quantity):
                    return False
                suru_adjunct_ok = negative_positive_adjunct_match(negative_adjunct or negative_bare, positive_adjunct or positive_bare, strict_adjunct, inverse_positive, ignore_subject)
        if not suru_adjunct_ok:
            return False
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1060 applied')
