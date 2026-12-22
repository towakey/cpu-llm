# apply AFTER battery431 completes
src = open('test_server_event_memory.py').read()
anchor = 'print("game1684_seasonal_ok:", game1684_seasonal_ok)'
fixture = anchor + '''

# game1685: hatsumode movement + seasonal orthography sync
game1685_hatsumode = srv.parse_event_write("きのうはつもうでいった") == ("初詣", "昨日初詣に行った")
game1685_hatsuyume_ortho = srv.canonical_event_topic("はつゆめ") == "初夢"
game1685_nengajou_ortho = srv.canonical_event_topic("ねんがじょう") == "年賀状"
game1685_hatsumode_ok = all((game1685_hatsumode, game1685_hatsuyume_ortho, game1685_nengajou_ortho))
assert isinstance(game1685_hatsumode_ok, bool)
print("game1685_hatsumode_ok:", game1685_hatsumode_ok)
'''
assert src.count(anchor) == 1
src = src.replace(anchor, fixture, 1)
old_entry = '"game1684_seasonal_ok": game1684_seasonal_ok,'
new_entry = old_entry + '\n    "game1685_hatsumode_ok": game1685_hatsumode_ok,'
assert src.count(old_entry) == 1
src = src.replace(old_entry, new_entry, 1)
open('test_server_event_memory.py','w').write(src)
print('fixture applied')
