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
fixture = '''# #1437: は-topic particle after time word in plan corrections (`いや、来週は皮膚科に行く`)
# — the write path strips topic-は but the correction fragment regex could not match it,
# so the input fell through to an independent plan write and the target survived (scan 971)
import copy as _copy1437
game1437_saved_index = _copy1437.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("来週歯医者に行く")
post("いや、来週は皮膚科に行く")
game1437_a = srv.experience_index.get("歯医者")
game1437_b = srv.experience_index.get("皮膚科")
srv.experience_index.clear()
srv.experience_index.update(game1437_saved_index)
game1437_ok = all((
    game1437_a in (None, []),
    game1437_b == ["来週皮膚科に行く予定"],
))
assert isinstance(game1437_ok, bool)
print("game1437_ha_topic_plan_correction_ok:", game1437_ok)

'''
text = text[:insert_at] + fixture + text[insert_at:]
old = '    "game1438_jitsuha_correction_filler_ok": game1438_ok,'
new = old + '\n    "game1437_ha_topic_plan_correction_ok": game1437_ok,'
assert old in text
text = text.replace(old, new, 1)
p.write_text(text)
print("fixture1437 inserted")
