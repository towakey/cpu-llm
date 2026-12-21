src = open('test_server_event_memory.py').read()
anchor = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(anchor) == 1
block = '''game1577_kotatsu = srv.parse_event_write("昨日こたつでみかんを食べた")
game1577_umi = srv.parse_event_write("昨日うみでみかんを食べた")
game1577_futon = srv.parse_event_write("昨日ふとんでみかんを食べた")
game1577_oden = srv.parse_event_write("昨日おでんを食べた")
game1577_oden_chain = srv.parse_event_write("昨日コンビニでおでんを買った")
game1577_ok = all((
    game1577_kotatsu == ("みかん", "昨日みかんをこたつで食べた"),
    game1577_umi == ("みかん", "昨日みかんをうみで食べた"),
    game1577_futon == ("みかん", "昨日みかんをふとんで食べた"),
    game1577_oden == ("おでん", "昨日おでんを食べた"),
    game1577_oden_chain == ("おでん", "昨日おでんをコンビニで買った"),
))
''' + anchor
src = src.replace(anchor, block)
anchor2 = '    "game1576_verbphrase_countdown_ok": game1576_ok,'
assert src.count(anchor2) == 1
src = src.replace(anchor2, anchor2 + '\n    "game1577_hiragana_place_ok": game1577_ok,')
open('test_server_event_memory.py','w').write(src)
import ast; ast.parse(src)
print('fixture ok')
