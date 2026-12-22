# apply AFTER battery425 completes
src = open('test_server_event_memory.py').read()
anchor = 'print("game1672_transport_ok:", game1672_transport_ok)'
fixture = anchor + '''

# game1673: morning routine hh — daily-frequency hygiene/wake inputs
game1673_kao = srv.parse_event_write("きのうかおあらった") is not None and "顔" in srv.parse_event_write("きのうかおあらった")[1]
game1673_ha = srv.parse_event_write("きのうはをみがいた") is not None
game1673_hayaoki = srv.parse_event_write("きのうはやおきした") is not None
game1673_mezame = srv.parse_event_write("きのうめがさめた") is not None
game1673_morning_ok = all((game1673_kao, game1673_ha, game1673_hayaoki, game1673_mezame))
assert isinstance(game1673_morning_ok, bool)
print("game1673_morning_ok:", game1673_morning_ok)
'''
assert src.count(anchor) == 1
src = src.replace(anchor, fixture, 1)
old_entry = '"game1672_transport_ok": game1672_transport_ok,'
new_entry = old_entry + '\n    "game1673_morning_ok": game1673_morning_ok,'
assert src.count(old_entry) == 1
src = src.replace(old_entry, new_entry, 1)
open('test_server_event_memory.py','w').write(src)
print('fixture applied')
