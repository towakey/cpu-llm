"""#1430 fixture"""
from pathlib import Path
import re
p = Path("test_server_event_memory.py")
text = p.read_text()
anchor = "game1228_ok = all(("
fixture = '''#1430 object-event manner correction — `昨日映画をゆっくり見た` + `いや、強く見た` was
# ack-without-effect + fake-stem junk write. adjunct-carrying object targets stay honest
# scope boundary
import copy as _copy1430
game1430_saved_index = _copy1430.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("昨日映画をゆっくり見た")
game1430_subst_ack = post("いや、強く見た")
game1430_subst_state = srv.experience_index.get("映画") == ["昨日映画を強く見た"] and srv.experience_index.get("見") is None
srv.experience_index.clear()
post("昨日映画を見た")
game1430_add_ack = post("いや、ゆっくり見た")
game1430_add_state = srv.experience_index.get("映画") == ["昨日映画をゆっくり見た"]
srv.experience_index.clear()
srv.experience_index.update(game1430_saved_index)
game1430_ok = all((
    game1430_subst_state and game1430_subst_ack == "はい。",
    game1430_add_state and game1430_add_ack == "はい。",
))
print("game1430_object_manner_correction_ok:", game1430_ok)

'''
assert anchor in text
text = text.replace(anchor, fixture + anchor, 1)
m = re.search(r'    "game1427_solo_correction_ok": game1427_ok,\n', text)
assert m
text = text[:m.end()] + '    "game1430_object_manner_correction_ok": game1430_ok,\n' + text[m.end():]
p.write_text(text)
print("fixture inserted")
