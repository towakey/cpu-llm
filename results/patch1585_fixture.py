src = open('test_server_event_memory.py').read()
anchor = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(anchor) == 1
block = '''game1585_uta = srv.parse_event_write("昨日うたをうたった")
game1585_denwa = srv.parse_event_write("昨日でんわをかけた")
game1585_kusuri = srv.parse_event_write("昨日くすりをのんだ")
game1585_tegami = srv.parse_event_write("昨日てがみをかいた")
game1585_ok = all((
    game1585_uta == ("歌", "昨日歌を歌った"),
    game1585_denwa == ("電話", "昨日電話をかけた"),
    game1585_kusuri == ("薬", "昨日薬を飲んだ"),
    game1585_tegami == ("手紙", "昨日手紙をかいた"),
))
''' + anchor
src = src.replace(anchor, block)
anchor2 = '    "game1584_chain_orthography_ok": game1584_ok,'
assert src.count(anchor2) == 1
src = src.replace(anchor2, anchor2 + '\n    "game1585_topic_lexicon_extension_ok": game1585_ok,')
open('test_server_event_memory.py','w').write(src)
import ast; ast.parse(src)
print('fixture ok')
