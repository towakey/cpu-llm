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
fixture = '''# #1441: adjunct-subset leniency in future yes/no verification — `母と泳ぐ？` with
# `明日母と計測館で泳ぐ予定` in memory was a false denial (scan 985): the query verb
# captures adjunct+verb wholesale and composite plans never endswith-match. leniency
# accepts when base verb matches AND adjunct is verbatim in the surface (self-limiting)
import copy as _copy1441
game1441_saved_index = _copy1441.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("明日母と計測館で泳ぐ")
game1441_a = post("母と泳ぐ？")
game1441_b = post("父と泳ぐ？")
srv.experience_index.clear()
srv.experience_index.update(game1441_saved_index)
game1441_ok = all((
    game1441_a == "はい。明日母と計測館で泳ぐ予定。",
    "覚えていません" in game1441_b,
))
assert isinstance(game1441_ok, bool)
print("game1441_future_adjunct_subset_leniency_ok:", game1441_ok)

# #1442: それ-deictic bare followups (`それはいつ？`/`それ誰と？`) — false denial family
# (scan 986). pure discourse deixis pointing at the same primed event
import copy as _copy1442
game1442_saved_index = _copy1442.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("昨日母と泳いだ")
game1442_a = post("それはいつ？")
srv.experience_index.clear()
post("昨日母と泳いだ")
game1442_b = post("それ誰と？")
srv.experience_index.clear()
srv.experience_index.update(game1442_saved_index)
game1442_ok = all((
    game1442_a == "昨日母と泳いだ。",
    game1442_b == "昨日母と泳いだ。",
))
assert isinstance(game1442_ok, bool)
print("game1442_sore_deictic_followup_ok:", game1442_ok)

'''
text = text[:insert_at] + fixture + text[insert_at:]
old = '    "game1440_weekend_cancellation_ok": game1440_ok,'
new = old + '\n    "game1441_future_adjunct_subset_leniency_ok": game1441_ok,\n    "game1442_sore_deictic_followup_ok": game1442_ok,'
assert old in text
text = text.replace(old, new, 1)
p.write_text(text)
print("fixtures inserted")
