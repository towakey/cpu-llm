# apply AFTER battery424 completes
src = open('test_server_event_memory.py').read()
anchor = 'print("game1669_soudan_ok:", game1669_soudan_ok)'
fixture = anchor + '''

# game1670: hh intransitive visitor/sound verbs — 友達が来た is a daily-log staple that
# stayed honest-None because hh きた never reached the occurrence frame. が-keyed
# conversion (北 homophone safety) + bare-safe single-reading わらった/ほえた
game1670_kita = srv.parse_event_write("きのうともだちがきた") == ("友達", "昨日友達が来た")
game1670_waratta = srv.parse_event_write("きのうあかちゃんがわらった") is not None
game1670_hoeta = srv.parse_event_write("きのういぬがほえた") is not None
game1670_kita_ctrl = srv.parse_event_write("昨日北に行った") is not None
game1670_visitor_ok = all((game1670_kita, game1670_waratta, game1670_hoeta, game1670_kita_ctrl))
assert isinstance(game1670_visitor_ok, bool)
print("game1670_visitor_ok:", game1670_visitor_ok)
'''
assert src.count(anchor) == 1
src = src.replace(anchor, fixture, 1)
old_entry = '"game1669_soudan_ok": game1669_soudan_ok,'
new_entry = old_entry + '\n    "game1670_visitor_ok": game1670_visitor_ok,'
assert src.count(old_entry) == 1
src = src.replace(old_entry, new_entry, 1)
open('test_server_event_memory.py','w').write(src)
print('fixture applied')
