from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''game1037_negative_ack = post("昨日20メートル観測塔行かなかった")
game1037_negative_state = not srv.experience_index
srv.experience_index.clear()
game1037_malformed_ack = post("十十メートル観測塔行った")
'''
new='''game1037_negative_ack = post("昨日20メートル観測塔行かなかった")
game1037_negative_exact = post("昨日20メートル観測塔行かなかった？")
game1037_negative_bare = post("昨日観測塔行かなかった？")
game1037_negative_state = srv.experience_index.get("行き") == ["昨日20メートル観測塔に行かなかった"]
srv.experience_index.clear()
game1037_timeless_negative_ack = post("20メートル観測塔行かなかった")
game1037_timeless_negative_state = not srv.experience_index
srv.experience_index.clear()
game1037_malformed_ack = post("十十メートル観測塔行った")
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    srv.parse_event_write("昨日20メートル観測塔行かなかった") is None,
    srv.parse_event_write_discourse("十十メートル観測塔行った") is None,
'''
new='''    srv.parse_event_write("昨日20メートル観測塔行かなかった") == ("行き", "昨日20メートル観測塔に行かなかった"),
    srv.parse_event_write("20メートル観測塔行かなかった") is None,
    srv.parse_event_write_discourse("十十メートル観測塔行った") is None,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    and game1037_negative_state and game1037_malformed_state
'''
new='''    and game1037_negative_state and game1037_timeless_negative_state and game1037_malformed_state
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    and game1037_negative_ack.startswith("すみません") and game1037_malformed_ack.startswith("すみません")
'''
new='''    and game1037_negative_ack == "はい。" and game1037_negative_exact == "昨日20メートル観測塔に行かなかった。" and game1037_negative_bare.startswith("すみません")
    and game1037_timeless_negative_ack.startswith("すみません") and game1037_malformed_ack.startswith("すみません")
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('negative fixture corrected')
