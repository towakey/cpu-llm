src = open('test_server_event_memory.py').read()
anchor = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(anchor) == 1
block = '''game1586_okuru = srv.parse_event_write("昨日てがみをおくった")
game1586_tsukuru = srv.parse_event_write("昨日ぱんをつくった")
game1586_arau = srv.parse_event_write("昨日ふくをあらった")
game1586_ok = all((
    game1586_okuru == ("手紙", "昨日手紙を送った"),
    game1586_tsukuru == ("パン", "昨日パンを作った"),
    game1586_arau is not None and game1586_arau[1].endswith("洗った"),
))
''' + anchor
src = src.replace(anchor, block)
anchor2 = '    "game1585_topic_lexicon_extension_ok": game1585_ok,'
assert src.count(anchor2) == 1
src = src.replace(anchor2, anchor2 + '\n    "game1586_verb_lexicon_extension_ok": game1586_ok,')
open('test_server_event_memory.py','w').write(src)
import ast; ast.parse(src)
print('fixture ok')
