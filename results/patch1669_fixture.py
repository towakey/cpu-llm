src = open('test_server_event_memory.py').read()
anchor = 'print("game1668_hh_parity_ok:", game1668_hh_parity_ok)'
fixture = anchor + '''

# game1669: そうだん junk-topic closure — hh input backtracked into a ん-topic write-ack
# lying. conversion fixes the user-facing class; central ん-guard makes residual
# unconverted inputs honest-None instead of junk
game1669_soudan = srv.parse_event_write("きのうちちにそうだんした") is not None and srv.parse_event_write("きのうちちにそうだんした")[0] == "相談"
game1669_nn_guard = srv.canonical_event_topic("ん") is None
game1669_hanashi_ctrl = srv.canonical_event_topic("話") == "話"
game1669_soudan_ok = all((game1669_soudan, game1669_nn_guard, game1669_hanashi_ctrl))
assert isinstance(game1669_soudan_ok, bool)
print("game1669_soudan_ok:", game1669_soudan_ok)
'''
assert src.count(anchor) == 1
src = src.replace(anchor, fixture, 1)
old_entry = '"game1668_hh_parity_ok": game1668_hh_parity_ok,'
new_entry = old_entry + '\n    "game1669_soudan_ok": game1669_soudan_ok,'
assert src.count(old_entry) == 1
src = src.replace(old_entry, new_entry, 1)
open('test_server_event_memory.py','w').write(src)
print('fixture1669 applied')
