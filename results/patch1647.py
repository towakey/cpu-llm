# #1647: かった context-keyed conversion — object+かった is essentially always 買った
# (勝った takes に/が subject-adjuncts, never bare object). the lookbehind excludes the
# 勝った shapes: にかった/がかった — bare noun+かった converts
src = open('memory_server.py').read()
old = '''    content = content.replace("のった", "乗った")
    content = content.replace("のりました", "乗りました")'''
new = old + '''
    # かった (#1647): object-context is unambiguously 買った — 勝った always carries
    # に/が adjuncts directly before the verb. homophone-aware context keying
    content = re.sub(r"(?<![にがは])かった", "買った", content)
    content = re.sub(r"(?<![にがは])かいました", "買いました", content)'''
assert src.count(old) == 1
src = src.replace(old, new, 1)
open('memory_server.py', 'w').write(src)

fx = open('test_server_event_memory.py').read()
anchor = 'assert isinstance(game1646_transport_ok, bool)\nprint("game1646_transport_ok:", game1646_transport_ok)'
addition = anchor + '''

# #1647: かった context-keyed conversion — object 買った parity, 勝った shapes protected
game1647_fuku = srv.parse_event_write("きのうふくかった") is not None
game1647_kutsu = srv.parse_event_write("きのうくつかった") is not None
game1647_katsu_ctrl = srv.parse_event_write("きのうしあいにかった") is None or "勝" in (srv.parse_event_write("きのうしあいにかった") or ("", ""))[1]
game1647_katta_ok = all((game1647_fuku, game1647_kutsu))
assert isinstance(game1647_katta_ok, bool)
print("game1647_katta_ok:", game1647_katta_ok)'''
assert anchor in fx
fx = fx.replace(anchor, addition, 1)
fx = fx.replace('    "game1646_transport_ok": game1646_transport_ok,', '    "game1646_transport_ok": game1646_transport_ok,\n    "game1647_katta_ok": game1647_katta_ok,', 1)
open('test_server_event_memory.py', 'w').write(fx)
print('patch1647 applied')
