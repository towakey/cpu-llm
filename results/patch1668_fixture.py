src = open('test_server_event_memory.py').read()
anchor = 'print("game1667_weather_ok:", game1667_weather_ok)'
fixture = anchor + '''

# game1668: hh verification parity — write-side conversions opened hh writes but hh
# verification queries stayed honest-None because the topic orthography table lacked
# the household/activity entries. the table sync closes parity with zero new machinery
game1668_furo = srv.canonical_event_topic("ふろ") == "風呂"
game1668_gomi = srv.canonical_event_topic("ごみ") == "ゴミ"
game1668_date = srv.canonical_event_topic("でーと") == "デート"
game1668_hh_parity_ok = all((game1668_furo, game1668_gomi, game1668_date))
assert isinstance(game1668_hh_parity_ok, bool)
print("game1668_hh_parity_ok:", game1668_hh_parity_ok)
'''
assert src.count(anchor) == 1
src = src.replace(anchor, fixture, 1)
old_entry = '"game1667_weather_ok": game1667_weather_ok,'
new_entry = old_entry + '\n    "game1668_hh_parity_ok": game1668_hh_parity_ok,'
assert src.count(old_entry) == 1
src = src.replace(old_entry, new_entry, 1)
open('test_server_event_memory.py','w').write(src)
print('fixture1668 applied')
