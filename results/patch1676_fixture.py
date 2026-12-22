# apply AFTER battery426 completes
src = open('test_server_event_memory.py').read()
anchor = 'print("game1675_hanashi_ok:", game1675_hanashi_ok)'
fixture = anchor + '''

# game1676: online ordering fix — らいん→LINE fired inside おんらいん producing the
# mixed-script junk topic おんLINEかいぎ; longer-first conversion preempts
game1676_online = srv.parse_event_write("きのうおんらいんかいぎあった") is not None and "オンライン" in srv.parse_event_write("きのうおんらいんかいぎあった")[1] and "おんLINE" not in srv.parse_event_write("きのうおんらいんかいぎあった")[1]
game1676_line_ctrl = srv.parse_event_write("きのうらいんした") is not None
game1676_online_ok = all((game1676_online, game1676_line_ctrl))
assert isinstance(game1676_online_ok, bool)
print("game1676_online_ok:", game1676_online_ok)
'''
assert src.count(anchor) == 1
src = src.replace(anchor, fixture, 1)
old_entry = '"game1675_hanashi_ok": game1675_hanashi_ok,'
new_entry = old_entry + '\n    "game1676_online_ok": game1676_online_ok,'
assert src.count(old_entry) == 1
src = src.replace(old_entry, new_entry, 1)
open('test_server_event_memory.py','w').write(src)
print('fixture applied')
