"""#1423/#1424 fixtures"""
from pathlib import Path
import re
p = Path("test_server_event_memory.py")
text = p.read_text()
anchor = "game1228_ok = all(("
fixture = '''#1423 composite-adjunct segment-wise substitution (object-inclusive restatement) —
# `昨日映画を母と計測館で見た` + `いや、父と映画を見た` dropped the place, the third arm
# of the whole-replacement design flaw. #1424 time-carrying objectless fragment pass-through:
# `いや、おととい父と見た` fell through to a fake-stem junk write with the original surviving
import copy as _copy1423
game1423_saved_index = _copy1423.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("昨日母と計測館で映画を見た")
game1423_ack = post("いや、父と映画を見た")
game1423_state = srv.experience_index.get("映画") == ["昨日映画を父と計測館で見た"] and srv.experience_index.get("母") is None
srv.experience_index.clear()
post("昨日母と計測館で映画を見た")
game1424_ack = post("いや、おととい父と見た")
game1424_state = srv.experience_index.get("映画") == ["2日前映画を父と計測館で見た"] and srv.experience_index.get("見") is None and srv.experience_index.get("母") is None
srv.experience_index.clear()
post("昨日母と映画を見た")
game1424b_ack = post("いや、父と見た")
game1424b_state = srv.experience_index.get("映画") == ["昨日映画を父と見た"]
srv.experience_index.clear()
srv.experience_index.update(game1423_saved_index)
game1423_ok = all((
    game1423_state and game1423_ack == "はい。",
    game1424_state and game1424_ack == "はい。",
    game1424b_state and game1424b_ack == "はい。",
))
print("game1423_objincl_segment_time_passthrough_ok:", game1423_ok)

'''
assert anchor in text
text = text.replace(anchor, fixture + anchor, 1)
m = re.search(r'    "game1422[^"]*": game1422_ok,\n', text)
assert m
text = text[:m.end()] + '    "game1423_objincl_segment_time_passthrough_ok": game1423_ok,\n' + text[m.end():]
p.write_text(text)
print("fixture inserted")
