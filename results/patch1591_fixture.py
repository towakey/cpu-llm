src = open('test_server_event_memory.py').read()
old = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(old) == 1
fixture = '''game1591_hira_obj = srv.parse_event_write("ほんをよみたい")
game1591_bare_hira = srv.parse_event_write("よみたい")
game1591_kanji_ctrl = srv.parse_event_write("本を読みたい")
game1591_sushi_ctrl = srv.parse_event_write("寿司食べたい")
game1591_hon_ctrl = srv.parse_event_write("本読みたい")
game1591_kaeri = srv.parse_event_write("かえりたい")
# fused-stem reparse guard: bare hiragana desire must not split object=`よ`+stem=`み`
# (`よ見たい` garbage, write-ack lying); legitimate particleless object desires unaffected
game1591_ok = all((
    game1591_hira_obj == ("本", "本を読みたい"),
    game1591_bare_hira == ("読み", "読みたい"),
    game1591_kanji_ctrl == ("本", "本を読みたい"),
    game1591_sushi_ctrl == ("寿司", "寿司食べたい"),
    game1591_hon_ctrl == ("本", "本読みたい"),
    game1591_kaeri == ("帰り", "帰りたい"),
))
srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
src = src.replace(old, fixture, 1)
old2 = '''    "game1590_companion_orthography_ok": game1590_ok,'''
assert src.count(old2) == 1
src = src.replace(old2, old2 + '\n    "game1591_desire_hiragana_ok": game1591_ok,')
open('test_server_event_memory.py','w').write(src)
import ast; ast.parse(open('test_server_event_memory.py').read())
print('fixture applied')
