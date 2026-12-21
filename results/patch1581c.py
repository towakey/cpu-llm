src = open('memory_server.py').read()
old = '''        qa, qadj, qbase = split_event_action_quantity(match.group("action"))
        if qa and qbase:
            canonical_action = qa + qadj + HIRAGANA_DROP_WO_TO_KANJI.get(qbase, qbase)
        else:
            canonical_action = HIRAGANA_DROP_WO_TO_KANJI.get(match.group("action"), match.group("action"))'''
assert src.count(old) == 1
new = '''        # suffix replacement preserves the original quantity/adjunct order inside the
        # action (`母と2メートル買った`): split/reassembly reorders them and the correction
        # machinery misaligns into double-quantity corruption (battery339/340 pins)
        _qa, _qadj, qbase = split_event_action_quantity(match.group("action"))
        if qbase and match.group("action").endswith(qbase):
            canonical_action = match.group("action")[:-len(qbase)] + HIRAGANA_DROP_WO_TO_KANJI.get(qbase, qbase)
        else:
            canonical_action = HIRAGANA_DROP_WO_TO_KANJI.get(match.group("action"), match.group("action"))'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('fixed')
