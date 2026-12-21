src = open('test_server_event_memory.py').read()
anchor = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(anchor) == 1
block = '''game1575_touji = srv.parse_event_write("冬至にかぼちゃを食べた")
game1575_compound = srv.parse_event_write("冬至かぼちゃを食べた")
game1575_xmas_ctrl = srv.parse_event_write("クリスマスかぼちゃを食べた")
game1575_ok = all((
    game1575_touji == ("かぼちゃ", "冬至かぼちゃを食べた"),
    game1575_compound == ("冬至かぼちゃ", "冬至かぼちゃを食べた"),
    game1575_xmas_ctrl == ("クリスマスかぼちゃ", "クリスマスかぼちゃを食べた"),
))
''' + anchor
src = src.replace(anchor, block)
anchor2 = '    "game1574_restatement_redating_ok": game1574_ok,'
assert src.count(anchor2) == 1
src = src.replace(anchor2, anchor2 + '\n    "game1575_touji_registration_ok": game1575_ok,')
open('test_server_event_memory.py','w').write(src)
print('applied1575fixture')
