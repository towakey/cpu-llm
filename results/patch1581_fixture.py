src = open('test_server_event_memory.py').read()
anchor = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(anchor) == 1
block = '''game1581_quantity_ortho = srv.parse_event_write("昨日みずを3杯のんだ")
game1581_duration_ortho = srv.parse_event_write("昨日2時間ほんをよんだ")
game1581_kanji_ctrl = srv.parse_event_write("昨日水を3杯飲んだ")
game1581_ok = all((
    game1581_quantity_ortho == ("水", "昨日水を3杯飲んだ"),
    game1581_duration_ortho == ("本", "昨日本を2時間読んだ"),
    game1581_kanji_ctrl == ("水", "昨日水を3杯飲んだ"),
))
''' + anchor
src = src.replace(anchor, block)
anchor2 = '    "game1578_topic_orthography_ok": game1578_ok,'
assert src.count(anchor2) == 1
src = src.replace(anchor2, anchor2 + '\n    "game1581_quantity_orthography_ok": game1581_ok,')
open('test_server_event_memory.py','w').write(src)
import ast; ast.parse(src)
print('fixture ok')
