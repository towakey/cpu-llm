src = open('memory_server.py').read()
# extend table with negative forms (same unambiguous verbs)
old = '''    "つくる": "作る", "つくります": "作ります",
}'''
assert src.count(old) == 1
new = '''    "つくる": "作る", "つくります": "作ります",
    "たべなかった": "食べなかった", "たべませんでした": "食べませんでした",
    "のまなかった": "飲まなかった", "のみませんでした": "飲みませんでした",
    "よまなかった": "読まなかった", "よみませんでした": "読みませんでした",
    "みなかった": "見なかった", "みませんでした": "見ませんでした",
    "つくらなかった": "作らなかった", "つくりませんでした": "作りませんでした",
}'''
src = src.replace(old, new)
# apply in negative object write path
old2 = '''    event = time_word + clock_only_place(match) + topic + "を" + event_adjunct_from_match(match, skip_clock_place=True) + lead_quantity + action
    return topic, event'''
cnt = src.count(old2)
print('neg construction count:', cnt)
if cnt == 1:
    src = src.replace(old2, '''    qa, _nqadj, qbase = split_event_action_quantity(action)
    if qa and qbase:
        action = qa + HIRAGANA_DROP_WO_TO_KANJI.get(qbase, qbase)
    else:
        action = HIRAGANA_DROP_WO_TO_KANJI.get(action, action)
    event = time_word + clock_only_place(match) + topic + "を" + event_adjunct_from_match(match, skip_clock_place=True) + lead_quantity + action
    return topic, event''')
open('memory_server.py','w').write(src)
print('applied1582')
