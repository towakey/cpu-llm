# apply AFTER battery426 completes
src = open('test_server_event_memory.py').read()
anchor = 'print("game1673_morning_ok:", game1673_morning_ok)'
fixture = anchor + '''

# game1674: work-end phrase-keyed conversion — bare おわった is compound-verb-suffix
# class (structurally impossible per safety theorem); noun-keyed phrases are the safe
# conversion class. compound control must stay honest-None
game1674_shigoto = srv.parse_event_write("きのうしごとおわった") == ("仕事", "昨日仕事が終わった")
game1674_baito = srv.parse_event_write("きのうばいとおわった") == ("バイト", "昨日バイトが終わった")
game1674_gakkou = srv.parse_event_write("きのうがっこうおわった") == ("学校", "昨日学校が終わった")
game1674_compound_ctrl = srv.parse_event_write("きのうつかいおわった") is None
game1674_workend_ok = all((game1674_shigoto, game1674_baito, game1674_gakkou, game1674_compound_ctrl))
assert isinstance(game1674_workend_ok, bool)
print("game1674_workend_ok:", game1674_workend_ok)
'''
assert src.count(anchor) == 1
src = src.replace(anchor, fixture, 1)
old_entry = '"game1673_morning_ok": game1673_morning_ok,'
new_entry = old_entry + '\n    "game1674_workend_ok": game1674_workend_ok,'
assert src.count(old_entry) == 1
src = src.replace(old_entry, new_entry, 1)
open('test_server_event_memory.py','w').write(src)
print('fixture applied')
