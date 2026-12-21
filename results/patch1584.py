src = open('memory_server.py').read()
# extend table with te-forms and intransitive past forms (conservative unambiguous only)
old = '''    "たべなかった": "食べなかった", "たべませんでした": "食べませんでした",'''
assert src.count(old) == 1
new = '''    "たべて": "食べて", "のんで": "飲んで", "よんで": "読んで", "みて": "見て",
    "うたって": "歌って", "つくって": "作って",
    "およいで": "泳いで", "はしって": "走って", "あるいて": "歩いて", "あそんで": "遊んで",
    "ねた": "寝た", "おきた": "起きた", "はしった": "走った", "あるいた": "歩いた",
    "およいだ": "泳いだ", "かえった": "帰った", "あそんだ": "遊んだ", "うたった": "歌った",
    "たべなかった": "食べなかった", "たべませんでした": "食べませんでした",'''
src = src.replace(old, new)
# iterative suffix peel: chain-fused actions (`食べてねた`) canonicalize each verb layer.
# longest-first ordering is inherent in the table since multi-char entries match before
# shorter suffixes when both apply — peel repeats until no tail entry matches
old2 = '''        # suffix replacement preserves the original quantity/adjunct order inside the
        # action (`母と2メートル買った`): split/reassembly reorders them and the correction
        # machinery misaligns into double-quantity corruption (battery339/340 pins)
        _qa, _qadj, qbase = split_event_action_quantity(match.group("action"))
        if qbase and match.group("action").endswith(qbase):
            canonical_action = match.group("action")[:-len(qbase)] + HIRAGANA_DROP_WO_TO_KANJI.get(qbase, qbase)
        else:
            canonical_action = HIRAGANA_DROP_WO_TO_KANJI.get(match.group("action"), match.group("action"))'''
assert src.count(old2) == 1
new2 = '''        # suffix replacement preserves the original quantity/adjunct order inside the
        # action (`母と2メートル買った`): split/reassembly reorders them and the correction
        # machinery misaligns into double-quantity corruption (battery339/340 pins).
        # iterative peel handles chain-fused actions (`食べてねた` parses through THIS frame
        # with the whole chain as its action) — each verb layer canonicalizes independently
        canonical_action = match.group("action")
        for _peel in range(4):
            peeled = None
            for hira, kanji in sorted(HIRAGANA_DROP_WO_TO_KANJI.items(), key=lambda kv: -len(kv[0])):
                if len(canonical_action) > len(hira) and canonical_action.endswith(hira):
                    peeled = canonical_action[:-len(hira)] + kanji
                    break
            if peeled is None:
                if canonical_action in HIRAGANA_DROP_WO_TO_KANJI:
                    peeled = HIRAGANA_DROP_WO_TO_KANJI[canonical_action]
                else:
                    break
            canonical_action = peeled'''
src = src.replace(old2, new2)
open('memory_server.py','w').write(src)
print('applied1584')
