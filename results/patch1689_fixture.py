src = open('test_server_event_memory.py').read()
anchor = 'print("game1688_party_ok:", game1688_party_ok)'
assert src.count(anchor) == 1
fixture = anchor + '''

# #1689/#1690: desire-destination + orthography sync + warm-adjective collision closure
game1689_nihon = srv.parse_event_write("にほんいきたい") == ("日本", "日本に行きたい")
game1689_terebi = srv.parse_event_write("きのうてれびみた") == ("テレビ", "昨日テレビを見た")
game1690_atataka = srv.parse_event_write("きのうあたたかかった") == ("暖かかった", "昨日暖かかった")
game1689_batch_ok = all((game1689_nihon, game1689_terebi, game1690_atataka))
assert isinstance(game1689_batch_ok, bool)
print("game1689_batch_ok:", game1689_batch_ok)'''
src = src.replace(anchor, fixture, 1)
danchor = '"game1688_party_ok": game1688_party_ok,'
assert src.count(danchor) == 1
src = src.replace(danchor, danchor + '\n        "game1689_batch_ok": game1689_batch_ok,', 1)
open('test_server_event_memory.py','w').write(src)
print('fixture applied')
