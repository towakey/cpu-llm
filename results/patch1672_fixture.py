# apply AFTER battery425 completes
src = open('test_server_event_memory.py').read()
anchor = 'print("game1671_suru_parity_ok:", game1671_suru_parity_ok)'
if anchor not in src:
    anchor = 'print("game1670_visitor_ok:", game1670_visitor_ok)'
fixture = anchor + '''

# game1672: transport delay/movement hh — 電車遅れた/間に合わなかった daily-log staples;
# kanji frames exist so conversion-only closes the hh parity gap
game1672_okureta = srv.parse_event_write("きのうでんしゃおくれた") == ("電車", "昨日電車が遅れた")
game1672_maniawa = srv.parse_event_write("きのうでんしゃまにあわなかった") is not None
game1672_chikatetsu = srv.parse_event_write("きのうちかてつのった") == ("地下鉄", "昨日地下鉄に乗った")
game1672_aruite = srv.parse_event_write("きのうあるいていった") is not None
game1672_transport_ok = all((game1672_okureta, game1672_maniawa, game1672_chikatetsu, game1672_aruite))
assert isinstance(game1672_transport_ok, bool)
print("game1672_transport_ok:", game1672_transport_ok)
'''
assert src.count(anchor) == 1
src = src.replace(anchor, fixture, 1)
old_entry = '"game1670_visitor_ok": game1670_visitor_ok,'
new_entry = old_entry + '\n    "game1672_transport_ok": game1672_transport_ok,'
assert src.count(old_entry) == 1
src = src.replace(old_entry, new_entry, 1)
open('test_server_event_memory.py','w').write(src)
print('fixture applied')
