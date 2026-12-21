src = open('test_server_event_memory.py').read()
anchor = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(anchor) == 1
block = '''game1584_chain_ortho = srv.parse_event_write("昨日みかんをたべてねた")
game1584_chain_mixed = srv.parse_event_write("昨日みかんを食べてねた")
game1584_qty_ctrl = srv.parse_event_write("昨日みずを3杯のんだ")
game1584_adjunct_ctrl = srv.parse_event_write("昨日補強テープを母と2メートル買った")
game1584_ok = all((
    game1584_chain_ortho == ("みかん", "昨日みかんを食べて寝た"),
    game1584_chain_mixed == ("みかん", "昨日みかんを食べて寝た"),
    game1584_qty_ctrl == ("水", "昨日水を3杯飲んだ"),
    game1584_adjunct_ctrl == ("補強テープ", "昨日補強テープを母と2メートル買った"),
))
''' + anchor
src = src.replace(anchor, block)
anchor2 = '    "game1582_negative_plan_orthography_ok": game1582_ok,'
assert src.count(anchor2) == 1
src = src.replace(anchor2, anchor2 + '\n    "game1584_chain_orthography_ok": game1584_ok,')
open('test_server_event_memory.py','w').write(src)
import ast; ast.parse(src)
print('fixture ok')
