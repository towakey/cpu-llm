from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# 1. is_correction: delete-intent shapes are corrections, not facts — without this bare
#    `最後のは嘘` fell into the fact-write path and stored the garbage fact `最後の=嘘`
#    while the memory the user retracted kept being reported (lying-class)
old='''    if re.match(r"^(?:嘘|うっそー|うっそ|うそ)(?![ぁ-んァ-ン一-龥々])", uso_gate):
        return True
    return bool(re.match(r"^(いや|違う|違います|訂正|本当は)[、。:：]?\\s*", uso_gate))'''
new='''    if re.match(r"^(?:嘘|うっそー|うっそ|うそ)(?![ぁ-んァ-ン一-龥々])", uso_gate):
        return True
    if BARE_DELETE_RE.fullmatch(uso_gate) or DATE_TOPIC_DELETE_RE.fullmatch(uso_gate) or DATE_DELETE_RE.fullmatch(uso_gate) or BARE_MULTI_DELETE_RE.fullmatch(uso_gate) or BARE_DELETE_ALL_RE.fullmatch(uso_gate):
        return True
    return bool(re.match(r"^(いや|違う|違います|訂正|本当は)[、。:：]?\\s*", uso_gate))'''
assert s.count(old)==1
s=s.replace(old,new,1)
# 2. parse_event_correction not-prefix branch: process bare delete shapes directly
old2='''    if not prefix:
        if re.fullmatch(r"(?:嘘|うそ)(?:だ|です)?。?", correction_input):
            uso_delete = bare_uso_delete_target()
            if uso_delete:
                return uso_delete
        return None'''
new2='''    if not prefix:
        if re.fullmatch(r"(?:嘘|うそ)(?:だ|です)?。?", correction_input):
            uso_delete = bare_uso_delete_target()
            if uso_delete:
                return uso_delete
        # prefix-less delete shapes (`最後のは嘘`/`昨日のは嘘`): the same delete semantics as
        # their prefixed forms — without this they returned None here and fell through to the
        # fact-write path, storing `最後の=嘘` garbage while the retracted memory survived
        if BARE_DELETE_RE.fullmatch(correction_input):
            topic, old_event, target_date = bare_correction_target()
            if old_event:
                return "delete", topic, old_event, target_date
            return None
        date_topic_delete_direct = DATE_TOPIC_DELETE_RE.fullmatch(correction_input)
        if date_topic_delete_direct:
            old_event, target_date = dated_correction_candidate(date_topic_delete_direct.group("topic"), date_topic_delete_direct.group("time"))
            if old_event:
                return "delete", date_topic_delete_direct.group("topic"), old_event, target_date
            return None
        date_delete_direct = DATE_DELETE_RE.fullmatch(correction_input)
        if date_delete_direct:
            topic, _reference_event, _reference_date = bare_correction_target()
            old_event, target_date = dated_correction_candidate(topic, date_delete_direct.group("time"))
            if old_event:
                return "delete", topic, old_event, target_date
            return None
        return None'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
p.write_text(s)
print('patch1087 applied')
