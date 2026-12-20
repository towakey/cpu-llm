"""#1428 fixture"""
from pathlib import Path
import re
p = Path("test_server_event_memory.py")
text = p.read_text()
anchor = "game1228_ok = all(("
fixture = '''#1428 quantity-preserving adjunct substitution — `昨日母と2時間泳いだ` + `いや、父と泳いだ`
# was ack-without-effect + junk write: canonical intransitive surfaces compose as
# <adjunct><quantity><action>, so a quantity-free adjunct input substitutes only the
# adjunct segment. count-unit (回) targets stay excluded (EVENT_COUNT_KEY staleness)
import copy as _copy1428
game1428_saved_index = _copy1428.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("昨日母と2時間泳いだ")
game1428_ack = post("いや、父と泳いだ")
game1428_state = srv.experience_index.get("泳ぎ") == ["昨日父と2時間泳いだ"] and srv.experience_index.get("母") is None
srv.experience_index.clear()
post("昨日家で2時間泳いだ")
game1428_place_ack = post("いや、計測館で泳いだ")
game1428_place_state = srv.experience_index.get("泳ぎ") == ["昨日計測館で2時間泳いだ"]
srv.experience_index.clear()
srv.experience_index.update(game1428_saved_index)
game1428_ok = all((
    game1428_state and game1428_ack == "はい。",
    game1428_place_state and game1428_place_ack == "はい。",
))
print("game1428_quantity_preserving_adjunct_substitution_ok:", game1428_ok)

'''
assert anchor in text
text = text.replace(anchor, fixture + anchor, 1)
m = re.search(r'    "game1427[^"]*": game1427_ok,\n', text)
assert m
text = text[:m.end()] + '    "game1428_quantity_preserving_adjunct_substitution_ok": game1428_ok,\n' + text[m.end():]
p.write_text(text)
print("fixture inserted")
