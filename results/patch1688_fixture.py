src = open('test_server_event_memory.py').read()
anchor = 'print("game1686_dest_ok:", game1686_dest_ok)'
assert src.count(anchor) == 1
fixture = anchor + '''

# #1688: seasonal party destination keying
game1688_shinnenkai = srv.parse_event_write("きのうしんねんかいいった") == ("新年会", "昨日新年会に行った")
game1688_bounenkai = srv.parse_event_write("きのうぼうねんかいにいった") == ("忘年会", "昨日忘年会に行った")
game1688_party_ok = all((game1688_shinnenkai, game1688_bounenkai))
assert isinstance(game1688_party_ok, bool)
print("game1688_party_ok:", game1688_party_ok)'''
src = src.replace(anchor, fixture, 1)
danchor = '"game1686_dest_ok": game1686_dest_ok,'
assert src.count(danchor) == 1
src = src.replace(danchor, danchor + '\n        "game1688_party_ok": game1688_party_ok,', 1)
open('test_server_event_memory.py','w').write(src)
print('fixture applied')
