# apply AFTER battery430 completes
src = open('test_server_event_memory.py').read()
anchor = 'print("game1682_comm_ok:", game1682_comm_ok)'
fixture = anchor + '''

# game1683: visitor/return-source/play keyed wave
game1683_tomodachi = srv.parse_event_write("きのうともだちきた") == ("友達", "昨日友達が来た")
game1683_sensei = srv.parse_event_write("きのうせんせいきた") is not None
game1683_neko = srv.parse_event_write("きのうねこきた") == ("猫", "昨日猫が来た")
game1683_gakkou_kaeri = srv.parse_event_write("きのうがっこうからかえった") is not None and srv.parse_event_write("きのうがっこうからかえった")[0] == "学校"
game1683_asonda = srv.parse_event_write("きのうおとうさんとあそんだ") is not None
game1683_visitor_ok = all((game1683_tomodachi, game1683_sensei, game1683_neko, game1683_gakkou_kaeri, game1683_asonda))
assert isinstance(game1683_visitor_ok, bool)
print("game1683_visitor_ok:", game1683_visitor_ok)
'''
assert src.count(anchor) == 1
src = src.replace(anchor, fixture, 1)
old_entry = '"game1682_comm_ok": game1682_comm_ok,'
new_entry = old_entry + '\n    "game1683_visitor_ok": game1683_visitor_ok,'
assert src.count(old_entry) == 1
src = src.replace(old_entry, new_entry, 1)
open('test_server_event_memory.py','w').write(src)
print('fixture applied')
