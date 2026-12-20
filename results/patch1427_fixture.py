"""#1427 fixture"""
from pathlib import Path
import re
p = Path("test_server_event_memory.py")
text = p.read_text()
anchor = "game1228_ok = all(("
fixture = '''#1427 solo-marker correction — `昨日母と計測館に行った` + `いや、一人で行った` was blocked
# by the quantity gate (一人 = numeral+人 false match) into ack-without-effect + junk write.
# solo markers are anti-companions not quantities; numeric multi-person (2人で) stays gated
import copy as _copy1427
game1427_saved_index = _copy1427.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("昨日母と計測館に行った")
game1427_solo_ack = post("いや、一人で行った")
game1427_solo_state = srv.experience_index.get("計測館") == ["昨日一人で計測館に行った"] and srv.experience_index.get("母") is None
srv.experience_index.clear()
post("昨日母と映画を見た")
game1427_obj_ack = post("いや、一人で見た")
game1427_obj_state = srv.experience_index.get("映画") == ["昨日映画を一人で見た"] and srv.experience_index.get("母") is None
srv.experience_index.clear()
srv.experience_index.update(game1427_saved_index)
game1427_ok = all((
    game1427_solo_state and game1427_solo_ack == "はい。",
    game1427_obj_state and game1427_obj_ack == "はい。",
))
print("game1427_solo_correction_ok:", game1427_ok)

'''
assert anchor in text
text = text.replace(anchor, fixture + anchor, 1)
m = re.search(r'    "game1426[^"]*": game1426_ok,\n', text)
assert m
text = text[:m.end()] + '    "game1427_solo_correction_ok": game1427_ok,\n' + text[m.end():]
p.write_text(text)
print("fixture inserted")
