# apply AFTER battery428 completes
src = open('test_server_event_memory.py').read()
anchor = 'print("game1678_leisure_ok:", game1678_leisure_ok)'
fixture = anchor + '''

# game1679: shopping noun-keyed first wave — object-noun keys the 買った reading;
# adjective-homophone control おかしかった must stay unconverted
game1679_fuku = srv.parse_event_write("きのうふくかった") == ("服", "昨日服を買った")
game1679_miyage = srv.parse_event_write("きのうみやげかった") is not None
game1679_kaban = srv.parse_event_write("きのうかばんかった") == ("鞄", "昨日鞄を買った")
game1679_chiketto = srv.parse_event_write("きのうちけっとかった") is not None
game1679_adj_ctrl = srv.parse_event_write("きのうおかしかった") is None
game1679_shopping_ok = all((game1679_fuku, game1679_miyage, game1679_kaban, game1679_chiketto, game1679_adj_ctrl))
assert isinstance(game1679_shopping_ok, bool)
print("game1679_shopping_ok:", game1679_shopping_ok)
'''
assert src.count(anchor) == 1
src = src.replace(anchor, fixture, 1)
old_entry = '"game1678_leisure_ok": game1678_leisure_ok,'
new_entry = old_entry + '\n    "game1679_shopping_ok": game1679_shopping_ok,'
assert src.count(old_entry) == 1
src = src.replace(old_entry, new_entry, 1)
open('test_server_event_memory.py','w').write(src)
print('fixture applied')
