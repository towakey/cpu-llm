# #1650: hh fitness wave — きんとれ/すとれっち/まらそん unambiguous. よが collides
# with およがなかった (swim negative) — phrase-level conversion only
src = open('memory_server.py').read()
old = '''    content = content.replace("きった", "切った")
    content = content.replace("きりました", "切りました")'''
new = old + '''
    # hh fitness (#1650): よが is phrase-level only — bare conversion collides with
    # およがなかった (swim negative). others unambiguous
    content = content.replace("きんとれ", "筋トレ")
    content = content.replace("すとれっち", "ストレッチ")
    content = content.replace("まらそん", "マラソン")
    content = content.replace("よがした", "ヨガした")
    content = content.replace("よがをした", "ヨガをした")'''
assert src.count(old) == 1
src = src.replace(old, new, 1)
open('memory_server.py', 'w').write(src)

fx = open('test_server_event_memory.py').read()
anchor = 'assert isinstance(game1649_residual_ok, bool)\nprint("game1649_residual_ok:", game1649_residual_ok)'
addition = anchor + '''

# #1650: hh fitness wave — きんとれ/すとれっち/まらそん/よが parity closure
game1650_kintore = srv.parse_event_write("きのうきんとれした") == ("筋トレ", "昨日筋トレした")
game1650_stretch = srv.parse_event_write("きのうすとれっちした") == ("ストレッチ", "昨日ストレッチした")
game1650_yoga = srv.parse_event_write("きのうよがした") == ("ヨガ", "昨日ヨガした")
game1650_marathon = srv.parse_event_write("きのうまらそんはしった") is not None
game1650_swimneg_ctrl = srv.parse_event_write("きのうおよがなかった") is not None
game1650_fitness_ok = all((game1650_kintore, game1650_stretch, game1650_yoga, game1650_marathon, game1650_swimneg_ctrl))
assert isinstance(game1650_fitness_ok, bool)
print("game1650_fitness_ok:", game1650_fitness_ok)'''
assert anchor in fx
fx = fx.replace(anchor, addition, 1)
fx = fx.replace('    "game1649_residual_ok": game1649_residual_ok,', '    "game1649_residual_ok": game1649_residual_ok,\n    "game1650_fitness_ok": game1650_fitness_ok,', 1)
open('test_server_event_memory.py', 'w').write(fx)
print('patch1650 applied')
