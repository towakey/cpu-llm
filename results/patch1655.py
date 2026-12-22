# #1655: bare 年内 topic repair — the fusion surface IS verbatim input (truthful echo)
# but the junk topic 年内映画 is unreachable. the established adverb topic-repair strip
# fixes indexing without touching the verbatim surface. 今年中に/年末までに stay
# documented — their surfaces are mangled upstream (inversion), needing the mini-arc
src = open('memory_server.py').read()
old = '"落ち着いたら", "いつかは", "いつか"):'
new = '"落ち着いたら", "いつかは", "いつか", "年内", "年内に"):'
assert src.count(old) == 1
src = src.replace(old, new, 1)
open('memory_server.py', 'w').write(src)

fx = open('test_server_event_memory.py').read()
anchor = 'assert isinstance(game1654_digital_ok, bool)\nprint("game1654_digital_ok:", game1654_digital_ok)'
addition = anchor + '''

# #1655: bare 年内 topic repair — verbatim surface kept, indexing fixed
game1655_nennai_r = srv.parse_event_write("年内映画を見た")
game1655_nennai = game1655_nennai_r is not None and game1655_nennai_r[0] == "映画"
game1655_nennai_surface = game1655_nennai_r is not None and game1655_nennai_r[1] == "年内映画を見た"
game1655_deadline_ok = all((game1655_nennai, game1655_nennai_surface))
assert isinstance(game1655_deadline_ok, bool)
print("game1655_deadline_ok:", game1655_deadline_ok)'''
assert anchor in fx
fx = fx.replace(anchor, addition, 1)
fx = fx.replace('    "game1654_digital_ok": game1654_digital_ok,', '    "game1654_digital_ok": game1654_digital_ok,\n    "game1655_deadline_ok": game1655_deadline_ok,', 1)
open('test_server_event_memory.py', 'w').write(fx)
print('patch1655 applied')
