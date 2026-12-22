src = open('test_server_event_memory.py').read()
anchor = 'print("game1703_absence_ok:", game1703_absence_ok)'
assert src.count(anchor) == 1
fixture = anchor + '''

# #1704: query-verification parity table sync — canonical topic check
game1704_fuku = srv.canonical_event_topic("ふく") == "服"
game1704_tokyo = srv.canonical_event_topic("とうきょう") == "東京"
game1704_pasokon = srv.canonical_event_topic("ぱそこん") == "パソコン"
game1704_atama = srv.canonical_event_topic("あたま") == "頭"
game1704_megane = srv.canonical_event_topic("めがね") == "眼鏡"
game1704_query_parity_ok = all((game1704_fuku, game1704_tokyo, game1704_pasokon, game1704_atama, game1704_megane))
assert isinstance(game1704_query_parity_ok, bool)
print("game1704_query_parity_ok:", game1704_query_parity_ok)'''
src = src.replace(anchor, fixture, 1)
danchor = '"game1703_absence_ok": game1703_absence_ok,'
assert src.count(danchor) == 1
src = src.replace(danchor, danchor + '\n        "game1704_query_parity_ok": game1704_query_parity_ok,', 1)
open('test_server_event_memory.py','w').write(src)
print('fixture applied')
