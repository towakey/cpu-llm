"""#1431 fixture"""
from pathlib import Path
import re
p = Path("test_server_event_memory.py")
text = p.read_text()
anchor = "game1228_ok = all(("
fixture = '''#1431 degree-word reclassification — `昨日ゆっくり泳いだ` + `いや、2時間泳いだ` dead-zoned:
# degree words land in the quantity slot but fail the replacement regex. reclassified as
# manner they compose exactly like game1410's manner-position adverbs
import copy as _copy1431
game1431_saved_index = _copy1431.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("昨日ゆっくり泳いだ")
game1431_add_ack = post("いや、2時間泳いだ")
game1431_add_state = srv.experience_index.get("泳ぎ") == ["昨日ゆっくり2時間泳いだ"]
srv.experience_index.clear()
post("昨日楽しく泳いだ")
game1431_pin_ack = post("いや、2時間泳いだ")
game1431_pin_state = srv.experience_index.get("泳ぎ") == ["昨日楽しく2時間泳いだ"]
srv.experience_index.clear()
srv.experience_index.update(game1431_saved_index)
game1431_ok = all((
    game1431_add_state and game1431_add_ack == "はい。",
    game1431_pin_state and game1431_pin_ack == "はい。",
))
print("game1431_degree_reclassification_ok:", game1431_ok)

'''
assert anchor in text
text = text.replace(anchor, fixture + anchor, 1)
m = re.search(r'    "game1430[^"]*": game1430_ok,\n', text)
assert m
text = text[:m.end()] + '    "game1431_degree_reclassification_ok": game1431_ok,\n' + text[m.end():]
p.write_text(text)
print("fixture inserted")
