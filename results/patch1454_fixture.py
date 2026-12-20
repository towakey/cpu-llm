from pathlib import Path
p = Path("test_server_event_memory.py")
text = p.read_text()
anchor = "game1228_ok = all((\n"
pos = text.find(anchor)
line_start = text.rfind("\n", 0, pos) + 1
lines = text[:line_start].split("\n")
i = len(lines) - 1
while i > 0 and (lines[i-1].startswith("#") or lines[i-1].strip() == ""):
    i -= 1
insert_at = sum(len(l) + 1 for l in lines[:i])
fixture = '''# #1454: object-desire object-change correction — coexistence+independent write before
# (scan 1033); object substitution with rekey, same-stem narrow scope
import copy as _copy1454
game1454_saved_index = _copy1454.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("パンが食べたい")
post("いや、寿司が食べたい")
game1454_state = dict(srv.experience_index)
srv.experience_index.clear()
srv.experience_index.update(game1454_saved_index)
game1454_ok = all((
    game1454_state.get("寿司") == ["寿司が食べたい"],
    "パン" not in game1454_state,
))
assert isinstance(game1454_ok, bool)
print("game1454_object_desire_correction_ok:", game1454_ok)

'''
text = text[:insert_at] + fixture + text[insert_at:]
old = '    "game1453_habitual_correction_pairing_ok": game1453_ok,'
new = old + '\n    "game1454_object_desire_correction_ok": game1454_ok,'
assert old in text
text = text.replace(old, new, 1)
p.write_text(text)
print("fixture inserted")
