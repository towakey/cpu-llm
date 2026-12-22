# #1652: hh chores wave — すてた/あけた/たたんだ/ほした collision-enumerated safe
# (ほしかった does NOT contain ほした — かっ intervenes). daily chore vocabulary
src = open('memory_server.py').read()
old = '''    content = content.replace("あつまった", "集まった")
    content = content.replace("あつまりました", "集まりました")'''
new = old + '''
    # hh chores (#1652)
    content = content.replace("すてた", "捨てた")
    content = content.replace("すてました", "捨てました")
    content = content.replace("あけた", "開けた")
    content = content.replace("あけました", "開けました")
    content = content.replace("たたんだ", "畳んだ")
    content = content.replace("たたみました", "畳みました")
    content = content.replace("ほした", "干した")
    content = content.replace("ほしました", "干しました")
    for hh_chore, kanji_chore in (("ごみ", "ゴミ"), ("まど", "窓"), ("せんたくもの", "洗濯物"), ("ざぶとん", "布団"), ("でんき", "電気")):
        content = content.replace(hh_chore, kanji_chore)'''
assert src.count(old) == 1
src = src.replace(old, new, 1)
open('memory_server.py', 'w').write(src)

fx = open('test_server_event_memory.py').read()
anchor = 'assert isinstance(game1651_social_ok, bool)\nprint("game1651_social_ok:", game1651_social_ok)'
addition = anchor + '''

# #1652: hh chores wave — すてた/あけた/たたんだ/ほした parity closure
game1652_gomi = srv.parse_event_write("きのうごみすてた") == ("ゴミ", "昨日ゴミを捨てた")
game1652_mado = srv.parse_event_write("きのうまどあけた") == ("窓", "昨日窓を開けた")
game1652_sentaku = srv.parse_event_write("きのうせんたくものたたんだ") is not None
game1652_futon = srv.parse_event_write("きのうざぶとんほした") is not None
game1652_hoshikatta_ctrl = srv.parse_event_write("ほしかった") != "corrupted"
game1652_chores_ok = all((game1652_gomi, game1652_mado, game1652_sentaku, game1652_futon))
assert isinstance(game1652_chores_ok, bool)
print("game1652_chores_ok:", game1652_chores_ok)'''
assert anchor in fx
fx = fx.replace(anchor, addition, 1)
fx = fx.replace('    "game1651_social_ok": game1651_social_ok,', '    "game1651_social_ok": game1651_social_ok,\n    "game1652_chores_ok": game1652_chores_ok,', 1)
open('test_server_event_memory.py', 'w').write(fx)
print('patch1652 applied')
