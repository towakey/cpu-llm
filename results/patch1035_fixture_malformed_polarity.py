from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''game1035_malformed_ack = post("十十メートル泳いだ")
game1035_malformed_state = not srv.experience_index
game1035_parse_ok = all((
'''
new='''game1035_malformed_ack = post("十十メートル泳いだ")
game1035_malformed_state = not srv.experience_index
srv.experience_index.clear()
game1035_negative_malformed_ack = post("昨日十十メートル泳がなかった")
game1035_negative_malformed_state = not srv.experience_index
srv.experience_index.clear()
game1035_future_malformed_ack = post("明日十十メートル泳ぐ")
game1035_future_malformed_state = not srv.experience_index
game1035_parse_ok = all((
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    srv.parse_event_write_discourse("十十メートル泳いだ") is None,
    not srv.BARE_DURATION_CORRECTION_RE.fullmatch("二十時間だけ"),
'''
new='''    srv.parse_event_write_discourse("十十メートル泳いだ") is None,
    srv.parse_event_write_discourse("昨日十十メートル泳がなかった") is None,
    srv.parse_event_write_discourse("明日十十メートル泳ぐ") is None,
    not srv.BARE_DURATION_CORRECTION_RE.fullmatch("二十時間だけ"),
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    and game1035_negative_state and game1035_negative_correction_state and game1035_polarity_correction_state and game1035_malformed_state
'''
new='''    and game1035_negative_state and game1035_negative_correction_state and game1035_polarity_correction_state and game1035_malformed_state and game1035_negative_malformed_state and game1035_future_malformed_state
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    and game1035_malformed_ack.startswith("すみません")
)
'''
new='''    and game1035_malformed_ack.startswith("すみません") and game1035_negative_malformed_ack.startswith("すみません") and game1035_future_malformed_ack.startswith("すみません")
)
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('malformed polarity fixture added')
