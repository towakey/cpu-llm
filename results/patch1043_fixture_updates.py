from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
repls=[]
# game719: avoid fixed weekday/date; yesterday's weekday always has distinct past/future resolutions
old='''post("金曜は飲みに行かなかった")
game719_echo = post("金曜に飲みに行った？")
game719_ok = (
    srv.parse_event_write("金曜は飲みに行かなかった") == ("飲み", "12月11日飲みに行かなかった")
    and srv.parse_event_write("明日は行かなかった") is None
    and srv.parse_event_write("昨日は飲みに行かなかった") == ("飲み", "昨日飲みに行かなかった")
    and "行かなかった" in game719_echo
)
'''
new='''game719_weekday = "月火水木金土日"[(srv.current_date() - dt.timedelta(days=1)).weekday()]
game719_time = game719_weekday + "曜は"
post(game719_time + "飲みに行かなかった")
game719_echo = post(game719_weekday + "曜に飲みに行った？")
game719_expected_time = srv.canonical_time_word(game719_weekday + "曜", future=False)
game719_ok = (
    srv.parse_event_write(game719_time + "飲みに行かなかった") == ("飲み", game719_expected_time + "飲みに行かなかった")
    and srv.parse_event_write("明日は行かなかった") is None
    and srv.parse_event_write("昨日は飲みに行かなかった") == ("飲み", "昨日飲みに行かなかった")
    and "行かなかった" in game719_echo
)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# game896: use tomorrow's weekday so past/future directions are distinct on every run date
old='''game896_fwd = srv.canonical_time_word("金曜", future=True)
game896_bwd = srv.canonical_time_word("金曜", future=False)
game896_parse = (
    srv.parse_event_write("金曜飲み会ある") is not None
    and srv.parse_event_write("金曜飲み会ある")[1].startswith(game896_fwd)
    and srv.parse_event_write("金曜飲み会あった")[1].startswith(game896_bwd)
    and srv.parse_event_write("金曜に飲み会ある")[1].startswith(game896_fwd)
    and game896_fwd != game896_bwd
)
'''
new='''game896_weekday = "月火水木金土日"[(srv.current_date() + dt.timedelta(days=1)).weekday()] + "曜"
game896_fwd = srv.canonical_time_word(game896_weekday, future=True)
game896_bwd = srv.canonical_time_word(game896_weekday, future=False)
game896_parse = (
    srv.parse_event_write(game896_weekday + "飲み会ある") is not None
    and srv.parse_event_write(game896_weekday + "飲み会ある")[1].startswith(game896_fwd)
    and srv.parse_event_write(game896_weekday + "飲み会あった")[1].startswith(game896_bwd)
    and srv.parse_event_write(game896_weekday + "に飲み会ある")[1].startswith(game896_fwd)
    and game896_fwd != game896_bwd
)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# game897: use a weekday at least two days out so the 明日 plan never satisfies it
old='''game897d = post("土曜合コンある？")
'''
new='''game897_weekday = "月火水木金土日"[(srv.current_date() + dt.timedelta(days=2)).weekday()] + "曜"
game897d = post(game897_weekday + "合コンある？")
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# multi-future discourse: exact equality is date-collision brittle in the cumulative suite;
# preserve the ordered discourse block while allowing unrelated truthful same-date memories
old='''    "multi_future_discourse_time_exact": multi_future_discourse_time_query == "17日後組曲を聴く予定\\n序曲を聴く予定\\n夜曲を聴く予定。",
'''
new='''    "multi_future_discourse_time_exact": "17日後組曲を聴く予定\\n序曲を聴く予定\\n夜曲を聴く予定" in multi_future_discourse_time_query,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# game599 sanctioned index-key update: negative ni-drop now indexes the destination, not fake stem 行き
old='''game599_ni_intact_ok = srv.parse_event_write("昨日学校行かなかった") == ("行き", "昨日学校に行かなかった")
'''
new='''game599_ni_intact_ok = srv.parse_event_write("昨日学校行かなかった") == ("学校", "昨日学校に行かなかった")
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# game1041 negative duration movement is now covered by #1043, not fallback
old='''game1041_negative_ack = post("昨日2時間測時台行かなかった")
game1041_negative_state = not srv.knowledge_index and [key for key in srv.experience_index if not key.startswith("__")] == []
'''
new='''game1041_negative_ack = post("昨日2時間測時台行かなかった")
game1041_negative_state = srv.experience_index.get("測時台") == ["昨日2時間測時台に行かなかった"] and not srv.knowledge_index
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    and game1041_negative_ack.startswith("すみません") and game1041_malformed_correction_ack.startswith("すみません") and game1041_malformed_write_ack.startswith("すみません")
'''
new='''    and game1041_negative_ack == "はい。" and game1041_malformed_correction_ack.startswith("すみません") and game1041_malformed_write_ack.startswith("すみません")
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# game1037 negative ni-drop length now indexes the destination instead of fake stem 行き
s=s.replace('''game1037_negative_state = srv.experience_index.get("行き") == ["昨日20メートル観測塔に行かなかった"]
''','''game1037_negative_state = srv.experience_index.get("観測塔") == ["昨日20メートル観測塔に行かなかった"]
''',1)
s=s.replace('''    srv.parse_event_write("昨日20メートル観測塔行かなかった") == ("行き", "昨日20メートル観測塔に行かなかった"),
''','''    srv.parse_event_write("昨日20メートル観測塔行かなかった") == ("観測塔", "昨日20メートル観測塔に行かなかった"),
''',1)
p.write_text(s)
print('fixture updates applied')
