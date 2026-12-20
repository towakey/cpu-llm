"""#1426 fixture"""
from pathlib import Path
import re
p = Path("test_server_event_memory.py")
text = p.read_text()
anchor = "game1228_ok = all(("
fixture = '''#1426 quantity-preserving manner correction — `昨日2時間泳いだ` + `いや、ゆっくり泳いだ`
# compose: pure-quantity targets keep their quantity (the manner correction doesn't
# address it). adjunct-carrying targets stay honest scope boundary
import copy as _copy1426
game1426_saved_index = _copy1426.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("昨日2時間泳いだ")
game1426_qty_ack = post("いや、ゆっくり泳いだ")
game1426_qty_state = srv.experience_index.get("泳ぎ") == ["昨日2時間ゆっくり泳いだ"]
srv.experience_index.clear()
post("昨日強く泳いだ")
game1426_subst_ack = post("いや、ゆっくり泳いだ")
game1426_subst_state = srv.experience_index.get("泳ぎ") == ["昨日ゆっくり泳いだ"]
srv.experience_index.clear()
srv.experience_index.update(game1426_saved_index)
game1426_ok = all((
    game1426_qty_state and game1426_qty_ack == "はい。",
    game1426_subst_state and game1426_subst_ack == "はい。",
))
print("game1426_quantity_preserving_manner_ok:", game1426_ok)

'''
assert anchor in text
text = text.replace(anchor, fixture + anchor, 1)
m = re.search(r'    "game1425[^"]*": game1425_ok,\n', text)
assert m
text = text[:m.end()] + '    "game1426_quantity_preserving_manner_ok": game1426_ok,\n' + text[m.end():]
p.write_text(text)
print("fixture inserted")
