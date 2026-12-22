# apply AFTER battery427 completes
src = open('test_server_event_memory.py').read()
anchor = 'print("game1677_health_ok:", game1677_health_ok)'
fixture = anchor + '''

# game1678: Xいった leisure movement — noun-keyed homophone resolution;
# 言った control must stay unconverted
game1678_onsen = srv.parse_event_write("きのうおんせんいった") == ("温泉", "昨日温泉に行った")
game1678_live = srv.parse_event_write("きのうらいぶいった") == ("ライブ", "昨日ライブに行った")
game1678_tsuri = srv.parse_event_write("きのうつりいった") == ("釣り", "昨日釣りに行った")
game1678_shibuya = srv.parse_event_write("きのうしぶやいった") == ("渋谷", "昨日渋谷に行った")
game1678_leisure_ok = all((game1678_onsen, game1678_live, game1678_tsuri, game1678_shibuya))
assert isinstance(game1678_leisure_ok, bool)
print("game1678_leisure_ok:", game1678_leisure_ok)
'''
assert src.count(anchor) == 1
src = src.replace(anchor, fixture, 1)
old_entry = '"game1677_health_ok": game1677_health_ok,'
new_entry = old_entry + '\n    "game1678_leisure_ok": game1678_leisure_ok,'
assert src.count(old_entry) == 1
src = src.replace(old_entry, new_entry, 1)
open('test_server_event_memory.py','w').write(src)
print('fixture applied')
