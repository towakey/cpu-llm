src = open('test_server_event_memory.py').read()
anchor = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(anchor) == 1
block = '''game1566_oyoida = srv.parse_event_write("昨日泳いだ泳いだ")
game1566_asonda = srv.parse_event_write("昨日遊んだ遊んだ")
game1566_hashitta = srv.parse_event_write("昨日走った走った")
game1566_valid = srv.parse_event_write("昨日泳いだ")
game1566_ok = all((
    game1566_oyoida is None,
    game1566_asonda is None,
    game1566_hashitta is None,
    game1566_valid is not None,
))
''' + anchor
src = src.replace(anchor, block)
anchor2 = '    "game1564_bare_day_validation_guard_ok": game1564_ok,'
assert src.count(anchor2) == 1
src = src.replace(anchor2, anchor2 + '\n    "game1566_da_euphony_reduplicated_guard_ok": game1566_ok,')
open('test_server_event_memory.py','w').write(src)
print('applied1566fixture')
