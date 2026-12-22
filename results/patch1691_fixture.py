src = open('test_server_event_memory.py').read()
anchor = 'print("game1689_batch_ok:", game1689_batch_ok)'
assert src.count(anchor) == 1
fixture = anchor + '''

# #1691: day-eval adjective coverage + やば strip collision fix
game1691_sugoi = srv.parse_event_write("きのうすごかった") == ("すごかった", "昨日すごかった")
game1691_yabai = srv.parse_event_write("きのうやばかった") == ("やばかった", "昨日やばかった")
game1691_hidoi = srv.parse_event_write("きのうひどかった") == ("ひどかった", "昨日ひどかった")
game1691_mendou = srv.parse_event_write("きのうめんどくさかった") == ("めんどくさかった", "昨日めんどくさかった")
game1691_muzukashii = srv.parse_event_write("きのうむずかしかった") == ("むずかしかった", "昨日むずかしかった")
game1691_dayeval_ok = all((game1691_sugoi, game1691_yabai, game1691_hidoi, game1691_mendou, game1691_muzukashii))
assert isinstance(game1691_dayeval_ok, bool)
print("game1691_dayeval_ok:", game1691_dayeval_ok)'''
src = src.replace(anchor, fixture, 1)
danchor = '"game1689_batch_ok": game1689_batch_ok,'
assert src.count(danchor) == 1
src = src.replace(danchor, danchor + '\n        "game1691_dayeval_ok": game1691_dayeval_ok,', 1)
open('test_server_event_memory.py','w').write(src)
print('fixture applied')
