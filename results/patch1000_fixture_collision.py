from pathlib import Path
path = Path('test_server_event_memory.py')
text = path.read_text()
repls = [
    ('srv.parse_future_yesno_plan_query("明日映画を見ますか") is None,', 'srv.parse_future_yesno_plan_query("明日映画を編みますか") is None,'),
    ('srv.parse_future_yesno_plan_query("9月14日走りますか") == ("9月14日", "", "走ります"),', 'srv.parse_future_yesno_plan_query("9月14日働きますか") == ("9月14日", "", "働きます"),'),
    ('post("9月14日走る")\ngame1000_intrans_cross = post("9月14日走りますか")', 'post("9月14日働く")\ngame1000_intrans_cross = post("9月14日働きますか")'),
    ('and game1000_intrans_cross == "はい。9月14日走る予定。"', 'and game1000_intrans_cross == "はい。9月14日働く予定。"'),
    ('object plans (`羊毛布を作りますか`) and objectless intransitives (`走りますか`) without', 'object plans (`羊毛布を作りますか`) and objectless intransitives (`働きますか`) without'),
]
for old, new in repls:
    assert text.count(old) == 1, old
    text = text.replace(old, new)
path.write_text(text)
print('patched')
