# #1653: hh health fixed-phrase conversions — ねつがでた/はいたかった/めがつかれた
src = open('memory_server.py').read()
old = '''    for hh_chore, kanji_chore in (("ごみ", "ゴミ"), ("まど", "窓"), ("せんたくもの", "洗濯物"), ("ざぶとん", "布団"), ("でんき", "電気")):
        content = content.replace(hh_chore, kanji_chore)'''
new = old + '''
    # hh health fixed phrases (#1653)
    content = content.replace("ねつがでた", "熱が出た")
    content = content.replace("はいたかった", "歯痛かった")
    content = content.replace("めがつかれた", "目が疲れた")'''
assert src.count(old) == 1
src = src.replace(old, new, 1)
open('memory_server.py', 'w').write(src)

fx = open('test_server_event_memory.py').read()
anchor = 'assert isinstance(game1652_chores_ok, bool)\nprint("game1652_chores_ok:", game1652_chores_ok)'
addition = anchor + '''

# #1653: hh health fixed-phrase conversions
game1653_netsu = srv.parse_event_write("きのうねつがでた") == ("熱", "昨日熱が出た")
game1653_ha = srv.parse_event_write("きのうはいたかった") == ("歯", "昨日歯痛かった")
game1653_health_ok = all((game1653_netsu, game1653_ha))
assert isinstance(game1653_health_ok, bool)
print("game1653_health_ok:", game1653_health_ok)'''
assert anchor in fx
fx = fx.replace(anchor, addition, 1)
fx = fx.replace('    "game1652_chores_ok": game1652_chores_ok,', '    "game1652_chores_ok": game1652_chores_ok,\n    "game1653_health_ok": game1653_health_ok,', 1)
open('test_server_event_memory.py', 'w').write(fx)
print('patch1653 applied')
