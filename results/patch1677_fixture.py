# apply AFTER battery427 completes
src = open('test_server_event_memory.py').read()
anchor = 'print("game1676_online_ok:", game1676_online_ok)'
fixture = anchor + '''

# game1677: health phrase-keyed conversion — daily-health-log staples; keyed phrases
# avoid the せき homophone family and the 行/言 boundary
game1677_seki = srv.parse_event_write("きのうせきでた") == ("咳", "昨日咳が出た")
game1677_netsu = srv.parse_event_write("きのうねつでた") == ("熱", "昨日熱が出た")
game1677_byouin = srv.parse_event_write("きのうびょういんいった") == ("病院", "昨日病院に行った")
game1677_wakuchin = srv.parse_event_write("きのうわくちんうった") is not None
game1677_health_ok = all((game1677_seki, game1677_netsu, game1677_byouin, game1677_wakuchin))
assert isinstance(game1677_health_ok, bool)
print("game1677_health_ok:", game1677_health_ok)
'''
assert src.count(anchor) == 1
src = src.replace(anchor, fixture, 1)
old_entry = '"game1676_online_ok": game1676_online_ok,'
new_entry = old_entry + '\n    "game1677_health_ok": game1677_health_ok,'
assert src.count(old_entry) == 1
src = src.replace(old_entry, new_entry, 1)
open('test_server_event_memory.py','w').write(src)
print('fixture applied')
