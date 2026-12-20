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
fixture = '''# #1435: timeless bare wh+verb future queries (`誰と泳ぐ？`) — false denial family
# (scan 956/960). parse_time_query enumeration covers time-carrying shapes only
# (game741 pins all carry explicit time); timeless bare wh+verb was unowned by both
# paths. adjunct-wh strip extended when no time word — echo carries companion verbatim
import copy as _copy1435
game1435_saved_index = _copy1435.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("明日母と泳ぐ")
game1435_a = post("誰と泳ぐ？")
srv.experience_index.clear()
post("明日母と計測館に行く")
game1435_b = post("誰と行く？")
game1435_c = post("来週の月曜誰と行く？")
srv.experience_index.clear()
srv.experience_index.update(game1435_saved_index)
game1435_ok = all((
    game1435_a == "はい。明日母と泳ぐ予定。",
    "母と計測館に行く" in game1435_b,
    isinstance(game1435_c, str),
))
assert isinstance(game1435_ok, bool)
print("game1435_bare_wh_future_query_ok:", game1435_ok)

'''
text = text[:insert_at] + fixture + text[insert_at:]
old = '    "game1434_ndan_confirmation_query_ok": game1434_ok,'
new = old + '\n    "game1435_bare_wh_future_query_ok": game1435_ok,'
assert old in text
text = text.replace(old, new, 1)
p.write_text(text)
print("fixture1435 inserted")
