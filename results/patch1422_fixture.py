"""#1422 fixture"""
from pathlib import Path
import re
p = Path("test_server_event_memory.py")
text = p.read_text()
anchor = "game1228_ok = all(("
fixture = '''#1422 composite-adjunct segment-wise substitution (object events) — `昨日映画を母と計測館で見た`
# + `いや、父と見た` dropped the never-retracted place 計測館で (whole-adjunct replacement,
# the object-event twin of #1421). game1093 simple-adjunct pins unaffected
import copy as _copy1422
game1422_saved_index = _copy1422.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("昨日母と計測館で映画を見た")
game1422_comp_ack = post("いや、父と見た")
game1422_comp_state = srv.experience_index.get("映画") == ["昨日映画を父と計測館で見た"] and srv.experience_index.get("計測館") == ["昨日映画を父と計測館で見た"] and srv.experience_index.get("母") is None
srv.experience_index.clear()
post("昨日母と映画を見た")
game1422_simple_ack = post("いや、友達と見た")
game1422_simple_state = srv.experience_index.get("映画") == ["昨日映画を友達と見た"]
srv.experience_index.clear()
srv.experience_index.update(game1422_saved_index)
game1422_ok = all((
    game1422_comp_state and game1422_comp_ack == "はい。",
    game1422_simple_state and game1422_simple_ack == "はい。",
))
print("game1422_objectless_composite_segment_substitution_ok:", game1422_ok)

'''
assert anchor in text
text = text.replace(anchor, fixture + anchor, 1)
m = re.search(r'    "game1421[^"]*": game1421_ok,\n', text)
assert m
text = text[:m.end()] + '    "game1422_objectless_composite_segment_substitution_ok": game1422_ok,\n' + text[m.end():]
p.write_text(text)
print("fixture inserted")
