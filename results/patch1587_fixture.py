src = open('test_server_event_memory.py').read()
anchor = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(anchor) == 1
block = '''game1587_shogatsu = srv.parse_event_write("しょうがつにそばをたべた")
game1587_oomisoka = srv.parse_event_write("おおみそかにそばをたべた")
game1587_xmas = srv.parse_event_write("くりすますにけーきをたべた")
game1587_monday = srv.parse_event_write("げつようびにほんをよんだ")
game1587_kanji_ctrl = srv.parse_event_write("月曜日に本を読んだ")
game1587_ok = all((
    game1587_shogatsu == ("そば", "正月そばを食べた"),
    game1587_oomisoka == ("そば", "12月31日そばを食べた"),
    game1587_xmas is not None and game1587_xmas[1].startswith("12月25日"),
    game1587_monday == game1587_kanji_ctrl,
))
''' + anchor
src = src.replace(anchor, block)
anchor2 = '    "game1586_verb_lexicon_extension_ok": game1586_ok,'
assert src.count(anchor2) == 1
src = src.replace(anchor2, anchor2 + '\n    "game1587_hiragana_timeword_ok": game1587_ok,')
open('test_server_event_memory.py','w').write(src)
import ast; ast.parse(src)
print('fixture ok')
