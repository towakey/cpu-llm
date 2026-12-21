src = open('memory_server.py').read()
old = '''        qa, _qadj, qbase = split_event_action_quantity(match.group("action"))
        if qa and qbase:
            canonical_action = qa + HIRAGANA_DROP_WO_TO_KANJI.get(qbase, qbase)
        else:
            canonical_action = HIRAGANA_DROP_WO_TO_KANJI.get(match.group("action"), match.group("action"))'''
assert src.count(old) == 1
new = '''        qa, qadj, qbase = split_event_action_quantity(match.group("action"))
        if qa and qbase:
            canonical_action = qa + qadj + HIRAGANA_DROP_WO_TO_KANJI.get(qbase, qbase)
        else:
            canonical_action = HIRAGANA_DROP_WO_TO_KANJI.get(match.group("action"), match.group("action"))'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('fixed')
