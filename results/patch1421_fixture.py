"""#1421 fixture"""
from pathlib import Path
import re
p = Path("test_server_event_memory.py")
text = p.read_text()
anchor = "game1228_ok = all(("
fixture = '''#1421 composite-adjunct segment-wise substitution — `昨日母と計測館に行った` +
# `いや、父と行った` dropped the never-retracted destination (whole-adjunct replacement)
# and cascaded: the followup `いや、水族館だった` had no destination left to correct.
# single-segment inputs substitute only the same-particle segment; simple adjuncts
# (game1160 pins) and multi-segment inputs unchanged
import copy as _copy1421
game1421_saved_index = _copy1421.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("昨日母と計測館に行った")
game1421_comp_ack = post("いや、父と行った")
game1421_comp_state = srv.experience_index.get("計測館") == ["昨日父と計測館に行った"] and srv.experience_index.get("母") is None
game1421_dest_ack = post("いや、水族館に行った")
game1421_dest_state = srv.experience_index.get("水族館") == ["昨日父と水族館に行った"]
srv.experience_index.clear()
post("昨日母と泳いだ")
game1421_simple_ack = post("いや、父と泳いだ")
game1421_simple_state = srv.experience_index.get("泳ぎ") == ["昨日父と泳いだ"]
srv.experience_index.clear()
srv.experience_index.update(game1421_saved_index)
game1421_ok = all((
    game1421_comp_state and game1421_comp_ack == "はい。",
    game1421_dest_state and game1421_dest_ack == "はい。",
    game1421_simple_state and game1421_simple_ack == "はい。",
))
print("game1421_composite_adjunct_segment_substitution_ok:", game1421_ok)

'''
assert anchor in text
text = text.replace(anchor, fixture + anchor, 1)
m = re.search(r'    "game1420[^"]*": game1420_ok,\n', text)
assert m
text = text[:m.end()] + '    "game1421_composite_adjunct_segment_substitution_ok": game1421_ok,\n' + text[m.end():]
p.write_text(text)
print("fixture inserted")
