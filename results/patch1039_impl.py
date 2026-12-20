from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def parse_count_text(count_text):
'''
new='''def wellformed_count_text(count_text):
    return bool(count_text) and (count_text.isdigit() or parse_count_text(count_text) > 0)


def malformed_quantity_numeral(quantity):
    number = re.match(EVENT_COUNT_NUMBER_CORE, quantity or "")
    return bool(number and not wellformed_count_text(number.group(0)))


def parse_count_text(count_text):
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# Oops: helper calls parse_count_text before definition at runtime only when invoked, which is fine in Python.
old='''def objectless_count_parse_result(match, reduction=False, intransitive=False):
    if intransitive:
'''
new='''def objectless_count_parse_result(match, reduction=False, intransitive=False):
    if not wellformed_count_text(match.group("count")):
        return None
    if intransitive:
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''def movement_count_parse_result(match, reduction=False):
    adjunct = event_adjunct_from_match(match)
'''
new='''def movement_count_parse_result(match, reduction=False):
    if not wellformed_count_text(match.group("count")):
        return None
    adjunct = event_adjunct_from_match(match)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    count_correction = EVENT_COUNT_CORRECTION_RE.fullmatch(rest)
    if count_correction:
        old_event = correction_candidates(
'''
new='''    count_correction = EVENT_COUNT_CORRECTION_RE.fullmatch(rest)
    if count_correction:
        if not wellformed_count_text(count_correction.group("count")):
            return None
        old_event = correction_candidates(
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    count_reduction = EVENT_COUNT_REDUCTION_RE.fullmatch(rest)
    if count_reduction:
        old_event = correction_candidates(
'''
new='''    count_reduction = EVENT_COUNT_REDUCTION_RE.fullmatch(rest)
    if count_reduction:
        if not wellformed_count_text(count_reduction.group("count")):
            return None
        old_event = correction_candidates(
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        duration = bare_duration.group("duration")
        if event_is_negative(old_event):
'''
new='''        duration = bare_duration.group("duration")
        if malformed_quantity_numeral(duration):
            return None
        if event_is_negative(old_event):
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    if objectless_count_quantity and count_quantity_value(objectless_count_quantity) is not None and objectless_count_action in ("した", "しました", "やった", "やりました"):
'''
new='''    if objectless_count_quantity and not malformed_quantity_numeral(objectless_count_quantity) and count_quantity_value(objectless_count_quantity) is not None and objectless_count_action in ("した", "しました", "やった", "やりました"):
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    bare_count = BARE_COUNT_CORRECTION_RE.fullmatch(raw_rest)
    if bare_count:
        # a bare count has no topic/action evidence, so unlike `そのうち...` it needs the
'''
new='''    bare_count = BARE_COUNT_CORRECTION_RE.fullmatch(raw_rest)
    if bare_count:
        if not wellformed_count_text(bare_count.group("count")):
            return None
        # a bare count has no topic/action evidence, so unlike `そのうち...` it needs the
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    bare_reduction = BARE_COUNT_REDUCTION_RE.fullmatch(rest)
    if bare_reduction:
        topic, old_event, target_date = bare_correction_target()
'''
new='''    bare_reduction = BARE_COUNT_REDUCTION_RE.fullmatch(rest)
    if bare_reduction:
        if not wellformed_count_text(bare_reduction.group("count")):
            return None
        topic, old_event, target_date = bare_correction_target()
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    qc_suru_quantity, qc_suru_adjunct, qc_suru_action = split_event_action_quantity(raw_rest[len(qc_suru_time):])
    if not qc_suru_quantity or qc_suru_action not in ("した", "しました"):
        qc_suru_quantity = ""
'''
new='''    qc_suru_quantity, qc_suru_adjunct, qc_suru_action = split_event_action_quantity(raw_rest[len(qc_suru_time):])
    if not qc_suru_quantity or qc_suru_action not in ("した", "しました") or malformed_quantity_numeral(qc_suru_quantity):
        qc_suru_quantity = ""
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        if copula_count:
            cc_event = DISCOURSE_WRITE_ADJACENT_EVENT
'''
new='''        if copula_count:
            if not wellformed_count_text(copula_count.group("count")):
                return None
            cc_event = DISCOURSE_WRITE_ADJACENT_EVENT
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''        if verb_count:
            vc_event = DISCOURSE_WRITE_ADJACENT_EVENT
'''
new='''        if verb_count:
            if not wellformed_count_text(verb_count.group("count")):
                return None
            vc_event = DISCOURSE_WRITE_ADJACENT_EVENT
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('malformed correction guards inserted')
