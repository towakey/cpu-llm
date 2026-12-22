src = open('test_server_event_memory.py').read()
anchor = 'print("game1685_hatsumode_ok:", game1685_hatsumode_ok)'
assert src.count(anchor) == 1
fixture = anchor + '''

# #1686: daily-destination movement keying
game1686_kaisha = srv.parse_event_write("きのうかいしゃいった") == ("会社", "昨日会社に行った")
game1686_gakkou = srv.parse_event_write("きのうがっこうにいった") == ("学校", "昨日学校に行った")
game1686_kaimono = srv.parse_event_write("きのうかいものいった") == ("買い物", "昨日買い物に行った")
game1686_super = srv.parse_event_write("きのうすーぱーいった") == ("スーパー", "昨日スーパーに行った")
game1686_conbini = srv.parse_event_write("きのうこんびにいった") == ("コンビニ", "昨日コンビニに行った")
game1686_dest_ok = all((game1686_kaisha, game1686_gakkou, game1686_kaimono, game1686_super, game1686_conbini))
assert isinstance(game1686_dest_ok, bool)
print("game1686_dest_ok:", game1686_dest_ok)'''
src = src.replace(anchor, fixture, 1)
# summary dict entry
danchor = '"game1685_hatsumode_ok": game1685_hatsumode_ok,'
assert src.count(danchor) == 1
src = src.replace(danchor, danchor + '\n        "game1686_dest_ok": game1686_dest_ok,', 1)
open('test_server_event_memory.py','w').write(src)
print('fixture applied')
