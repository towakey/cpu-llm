# apply AFTER battery429 completes
src = open('test_server_event_memory.py').read()
anchor = 'print("game1681_tool_ok:", game1681_tool_ok)'
fixture = anchor + '''

# game1682: communication 送った keyed wave
game1682_mail = srv.parse_event_write("きのうめーるおくった") == ("メール", "昨日メールを送った")
game1682_tegami = srv.parse_event_write("きのうてがみおくった") == ("手紙", "昨日手紙を送った")
game1682_nimotsu = srv.parse_event_write("きのうにもつおくった") == ("荷物", "昨日荷物を送った")
game1682_comm_ok = all((game1682_mail, game1682_tegami, game1682_nimotsu))
assert isinstance(game1682_comm_ok, bool)
print("game1682_comm_ok:", game1682_comm_ok)
'''
assert src.count(anchor) == 1
src = src.replace(anchor, fixture, 1)
old_entry = '"game1681_tool_ok": game1681_tool_ok,'
new_entry = old_entry + '\n    "game1682_comm_ok": game1682_comm_ok,'
assert src.count(old_entry) == 1
src = src.replace(old_entry, new_entry, 1)
open('test_server_event_memory.py','w').write(src)
print('fixture applied')
