src = open('memory_server.py').read()
old = '''        event = canonical_time_word(match.group("time") or "") + clock_only_place(match) + surface_topic + "を" + event_adjunct_from_match(match, skip_clock_place=True) + quantity + HIRAGANA_DROP_WO_TO_KANJI.get(match.group("action"), match.group("action"))
        return topic, event'''
assert src.count(old) == 1
new = '''        # action-internal quantity (`3杯のんだ`): the verb table keys are bare forms, so a
        # quantity-prefixed action misses the orthography canonicalization — split, map the
        # verb base, reassemble in the same order (write-ack lying: kanji query false denial)
        qa, _qadj, qbase = split_event_action_quantity(match.group("action"))
        if qa and qbase:
            canonical_action = qa + HIRAGANA_DROP_WO_TO_KANJI.get(qbase, qbase)
        else:
            canonical_action = HIRAGANA_DROP_WO_TO_KANJI.get(match.group("action"), match.group("action"))
        event = canonical_time_word(match.group("time") or "") + clock_only_place(match) + surface_topic + "を" + event_adjunct_from_match(match, skip_clock_place=True) + quantity + canonical_action
        return topic, event'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1581')
