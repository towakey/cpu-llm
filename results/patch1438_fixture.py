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
fixture = '''# #1438: 実は/本当は correction fillers — `いや、実は一人で見た` fell through to a
# junk-key objectless write (`見`) while the target survived (scan 972 write-ack lying)
import copy as _copy1438
game1438_saved_index = _copy1438.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("昨日母と映画を見た")
post("いや、実は一人で見た")
game1438_a = srv.experience_index.get("映画")
game1438_b = srv.experience_index.get("見")
srv.experience_index.clear()
srv.experience_index.update(game1438_saved_index)
game1438_ok = all((
    game1438_a == ["昨日映画を一人で見た"],
    game1438_b in (None, []),
))
assert isinstance(game1438_ok, bool)
print("game1438_jitsuha_correction_filler_ok:", game1438_ok)

'''
text = text[:insert_at] + fixture + text[insert_at:]
old = '    "game1436_polite_plan_correction_ok": game1436_ok,'
new = old + '\n    "game1438_jitsuha_correction_filler_ok": game1438_ok,'
assert old in text
text = text.replace(old, new, 1)
p.write_text(text)
print("fixture1438 inserted")
