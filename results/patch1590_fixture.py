import re
src = open('test_server_event_memory.py').read()
old = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(old) == 1
fixture = '''game1590_tomodachi = srv.parse_event_write("昨日ともだちとえいがをみた")
game1590_kanojo = srv.parse_event_write("昨日かのじょとけーきをたべた")
game1590_ane = srv.parse_event_write("昨日あねとほんをよんだ")
game1590_kanji_ctrl = srv.parse_event_write("昨日友達と映画を見た")
# residual documented: はは collides with the time-separator は (regex ordering, pin-dense) —
# ちち/あね/かのじょ all canonicalize correctly, only はは keeps the garbage fusion write-ack
game1590_ok = all((
    game1590_tomodachi == ("映画", "昨日映画を友達と見た"),
    game1590_kanojo == ("ケーキ", "昨日ケーキを彼女と食べた"),
    game1590_ane == ("本", "昨日本を姉と読んだ"),
    game1590_kanji_ctrl == ("映画", "昨日映画を友達と見た"),
))
srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
src = src.replace(old, fixture, 1)
old2 = '''    "game1588_topic_lexicon_batch2_ok": game1588_ok,'''
assert src.count(old2) == 1
src = src.replace(old2, old2 + '\n    "game1590_companion_orthography_ok": game1590_ok,')
open('test_server_event_memory.py','w').write(src)
import ast; ast.parse(open('test_server_event_memory.py').read())
print('fixture applied')
