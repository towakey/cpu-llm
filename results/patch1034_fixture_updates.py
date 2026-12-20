from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''    srv.parse_event_write("２回確認した") is None,
'''
new='''    srv.parse_event_write("２回確認した") == ("確認", "２回確認した"),
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    not srv.BARE_COUNT_CORRECTION_RE.fullmatch("５回やった"),
'''
new='''    bool(srv.BARE_COUNT_CORRECTION_RE.fullmatch("５回やった")),
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''srv.experience_index.clear()
game1034_standalone_ack = post("２回やった")
'''
new='''srv.experience_index.clear()
game1034_modifier_write = post("２回ぐらい走った")
game1034_modifier_recall = post("走りの経験は？")
game1034_modifier_state = srv.experience_index.get("走り") == ["２回走った"] and srv.experience_index.get("__counts__", {}).get("２回走った") == 2 and "ぐらい" not in srv.experience_index
srv.experience_index.clear()
game1034_standalone_ack = post("２回やった")
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    bool(srv.BARE_COUNT_CORRECTION_RE.fullmatch("２回だけ")),
'''
new='''    bool(srv.BARE_COUNT_CORRECTION_RE.fullmatch("２回だけ")),
    srv.parse_event_write("２回目確認した") is None,
    srv.parse_event_write("二十回目の確認をした") is None,
    srv.parse_event_write("２回かかった") is None,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    and game1034_object_state and game1034_movement_state and game1034_drop_state
'''
new='''    and game1034_modifier_state and game1034_object_state and game1034_movement_state and game1034_drop_state
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    and game1034_bare_ack == "はい。" and game1034_bare_recall == "昨日3回走った。"
'''
new='''    and game1034_bare_ack == "はい。" and game1034_bare_recall == "昨日3回走った。"
    and game1034_modifier_write == "はい。" and game1034_modifier_recall == "2回走った。"
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture updates patched')
