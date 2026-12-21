fx = open('test_server_event_memory.py').read()
old = '''        ("2週間後にくを食べる", ("にく", "2週間後にくを食べる予定")),'''
assert fx.count(old) == 1
fx = fx.replace(old, '''        ("2週間後にくを食べる", ("肉", "2週間後肉を食べる予定")),''')
anchor = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert fx.count(anchor) == 1
block = '''game1578_mizu = srv.parse_event_write("昨日みずをのんだ")
game1578_hon = srv.parse_event_write("昨日ほんをよんだ")
game1578_kanji_ctrl = srv.parse_event_write("昨日水を飲んだ")
game1578_kaita_ctrl = srv.parse_event_write("昨日えきをかいた")
game1578_ok = all((
    game1578_mizu == ("水", "昨日水を飲んだ"),
    game1578_hon == ("本", "昨日本を読んだ"),
    game1578_kanji_ctrl == ("水", "昨日水を飲んだ"),
    game1578_kaita_ctrl == ("えき", "昨日えきをかいた"),
))
''' + anchor
fx = fx.replace(anchor, block)
anchor2 = '    "game1577_hiragana_place_ok": game1577_ok,'
assert fx.count(anchor2) == 1
fx = fx.replace(anchor2, anchor2 + '\n    "game1578_topic_orthography_ok": game1578_ok,')
open('test_server_event_memory.py','w').write(fx)
import ast; ast.parse(fx)
print('fixture ok')
