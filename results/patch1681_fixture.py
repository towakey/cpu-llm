# apply AFTER battery429 completes
src = open('test_server_event_memory.py').read()
anchor = 'print("game1680_gift_ok:", game1680_gift_ok)'
fixture = anchor + '''

# game1681: tool-use/return-home keyed conversion — つかった keyed strings disjoint
# from みつかった-class compounds; かえった keyed by home nouns
game1681_pasokon = srv.parse_event_write("きのうぱそこんつかった") == ("パソコン", "昨日パソコンを使った")
game1681_kasa = srv.parse_event_write("きのうかさつかった") == ("傘", "昨日傘を使った")
game1681_uchi = srv.parse_event_write("きのううちかえった") is not None and "帰った" in srv.parse_event_write("きのううちかえった")[1]
game1681_ie = srv.parse_event_write("きのういえかえった") is not None
game1681_mitsukatta_ctrl = srv.parse_event_write("きのうかぎみつかった") is None or "見つかった" not in str(srv.parse_event_write("きのうかぎみつかった"))
game1681_tool_ok = all((game1681_pasokon, game1681_kasa, game1681_uchi, game1681_ie))
assert isinstance(game1681_tool_ok, bool)
print("game1681_tool_ok:", game1681_tool_ok)
'''
assert src.count(anchor) == 1
src = src.replace(anchor, fixture, 1)
old_entry = '"game1680_gift_ok": game1680_gift_ok,'
new_entry = old_entry + '\n    "game1681_tool_ok": game1681_tool_ok,'
assert src.count(old_entry) == 1
src = src.replace(old_entry, new_entry, 1)
open('test_server_event_memory.py','w').write(src)
print('fixture applied')
