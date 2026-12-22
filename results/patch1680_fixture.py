# apply AFTER battery428 completes
src = open('test_server_event_memory.py').read()
anchor = 'print("game1679_shopping_ok:", game1679_shopping_ok)'
fixture = anchor + '''

# game1680: gift/lending corruption closures — はなもらった leading-は junk topic な
# write-ack lying; おかねかした か-fusion; keyed noun phrases resolve readings
game1680_hana = srv.parse_event_write("きのうはなもらった") is not None and srv.parse_event_write("きのうはなもらった")[0] == "花"
game1680_kashita = srv.parse_event_write("きのうともだちにおかねかした") is not None and "貸した" in srv.parse_event_write("きのうともだちにおかねかした")[1]
game1680_karita = srv.parse_event_write("きのうおかねかりた") is not None
game1680_honkarita = srv.parse_event_write("きのうほんかりた") is not None
game1680_gift_ok = all((game1680_hana, game1680_kashita, game1680_karita, game1680_honkarita))
assert isinstance(game1680_gift_ok, bool)
print("game1680_gift_ok:", game1680_gift_ok)
'''
assert src.count(anchor) == 1
src = src.replace(anchor, fixture, 1)
old_entry = '"game1679_shopping_ok": game1679_shopping_ok,'
new_entry = old_entry + '\n    "game1680_gift_ok": game1680_gift_ok,'
assert src.count(old_entry) == 1
src = src.replace(old_entry, new_entry, 1)
open('test_server_event_memory.py','w').write(src)
print('fixture applied')
