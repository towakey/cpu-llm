# apply AFTER battery426 completes
src = open('test_server_event_memory.py').read()
anchor = 'print("game1674_workend_ok:", game1674_workend_ok)'
fixture = anchor + '''

# game1675: はなし junk-topic closure — leading-は strip corruption write-ack lying;
# phrase-keyed conversion preempts the strip
game1675_hanashi = srv.parse_event_write("きのうはなしした") is not None and srv.parse_event_write("きのうはなしした")[0] == "話"
game1675_hanashiwo = srv.parse_event_write("きのうはなしをした") is not None and "話" in srv.parse_event_write("きのうはなしをした")[1]
game1675_hanashi_ok = all((game1675_hanashi, game1675_hanashiwo))
assert isinstance(game1675_hanashi_ok, bool)
print("game1675_hanashi_ok:", game1675_hanashi_ok)
'''
assert src.count(anchor) == 1
src = src.replace(anchor, fixture, 1)
old_entry = '"game1674_workend_ok": game1674_workend_ok,'
new_entry = old_entry + '\n    "game1675_hanashi_ok": game1675_hanashi_ok,'
assert src.count(old_entry) == 1
src = src.replace(old_entry, new_entry, 1)
open('test_server_event_memory.py','w').write(src)
print('fixture applied')
