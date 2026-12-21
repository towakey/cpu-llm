src = open('test_server_event_memory.py').read()
anchor = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(anchor) == 1
block = '''game1588_eiga = srv.parse_event_write("昨日えいがをみた")
game1588_keki = srv.parse_event_write("くりすますにけーきをたべた")
game1588_ok = all((
    game1588_eiga == ("映画", "昨日映画を見た"),
    game1588_keki == ("ケーキ", "12月25日ケーキを食べた"),
))
''' + anchor
src = src.replace(anchor, block)
anchor2 = '    "game1587_hiragana_timeword_ok": game1587_ok,'
assert src.count(anchor2) == 1
src = src.replace(anchor2, anchor2 + '\n    "game1588_topic_lexicon_batch2_ok": game1588_ok,')
open('test_server_event_memory.py','w').write(src)
import ast; ast.parse(src)
print('fixture ok')
