src = open('test_server_event_memory.py').read()
anchor = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(anchor) == 1
block = '''game1582_neg_ortho = srv.parse_event_write("昨日みずをのまなかった")
game1583_plan_ortho = srv.parse_event_write("明日ほんをよむ予定")
game1583_plan_masu = srv.parse_event_write("明日ほんをよみます")
game1582_ok = all((
    game1582_neg_ortho == ("水", "昨日水を飲まなかった"),
    game1583_plan_ortho == ("本", "明日本を読む予定"),
    game1583_plan_masu == ("本", "明日本を読みます"),
))
''' + anchor
src = src.replace(anchor, block)
anchor2 = '    "game1581_quantity_orthography_ok": game1581_ok,'
assert src.count(anchor2) == 1
src = src.replace(anchor2, anchor2 + '\n    "game1582_negative_plan_orthography_ok": game1582_ok,')
open('test_server_event_memory.py','w').write(src)
import ast; ast.parse(src)
print('fixture ok')
