src = open('test_server_event_memory.py').read()
old = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(old) == 1
fixture = '''game1593_oyoida = srv.parse_event_write("昨日およいだ")
game1593_kanji_ctrl = srv.parse_event_write("昨日泳いだ")
game1593_neta = srv.parse_event_write("きのうねた")
game1593_hashitta = srv.parse_event_write("昨日はしった")
game1593_hashiru_ctrl = srv.parse_event_write("昨日走った")
game1593_hayaku_ctrl = srv.parse_event_write("昨日は早く起きた")
game1593_katta_excl = srv.parse_event_write("昨日かった")
# は-initial hiragana verbs survive the time-は strip (lookahead continuations);
# かった stays honest-None at the homophone boundary (買った/勝った/飼った)
game1593_ok = all((
    game1593_oyoida == ("泳ぎ", "昨日泳いだ"),
    game1593_kanji_ctrl == ("泳ぎ", "昨日泳いだ"),
    game1593_neta == ("寝", "昨日寝た"),
    game1593_hashitta == ("走り", "昨日走った"),
    game1593_hashiru_ctrl == ("走り", "昨日走った"),
    game1593_hayaku_ctrl == ("起き", "昨日早く起きた"),
    game1593_katta_excl is None,
))
srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
src = src.replace(old, fixture, 1)
old2 = '''    "game1592_nakya_hiragana_ok": game1592_ok,'''
assert src.count(old2) == 1
src = src.replace(old2, old2 + '\n    "game1593_intransitive_hiragana_ok": game1593_ok,')
open('test_server_event_memory.py','w').write(src)
import ast; ast.parse(open('test_server_event_memory.py').read())
print('fixture applied')
