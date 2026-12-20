# game1418 fixture: count-unit correction dead zone closure
from pathlib import Path
p = Path("test_server_event_memory.py")
text = p.read_text()
anchor = "game1228_ok = all(("
fixture = '''#1418 count-unit correction dead zone — #1416 registered セット/ラウンド/周回/ゲーム
# write-side only; `いや、3セット泳いだ` then double-write-corrupted (original survives +
# dateless write). strict same-unit gates compose automatically once the correction
# regexes admit the units
import copy as _copy1418
game1418_saved_index = _copy1418.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("昨日2セット泳いだ")
game1418_corr_ack = post("いや、3セット泳いだ")
game1418_corr_state = srv.experience_index.get("泳ぎ") == ["昨日3セット泳いだ"]
game1418_corr_recall = post("泳ぎの経験は？")
srv.experience_index.clear()
post("昨日2ラウンド泳いだ")
game1418_bare_ack = post("いや、3ラウンドだけ")
game1418_bare_state = srv.experience_index.get("泳ぎ") == ["昨日2ラウンド泳いだ"]
srv.experience_index.clear()
post("昨日2セット泳いだ")
game1418_cross_ack = post("いや、2時間泳いだ")
game1418_cross_state = srv.experience_index.get("泳ぎ") == ["昨日2時間泳いだ"]
srv.experience_index.clear()
# no-fire guard: different count units must not merge — coexistence is the pinned design
post("昨日2セット泳いだ")
game1418_nofire_ack = post("いや、3個食べた")
game1418_nofire_state = srv.experience_index.get("泳ぎ") == ["昨日2セット泳いだ"]
srv.experience_index.clear()
srv.experience_index.update(game1418_saved_index)
game1418_ok = all((
    game1418_corr_state and game1418_corr_ack == "はい。" and game1418_corr_recall == "昨日3セット泳いだ。",
    game1418_bare_state and game1418_bare_ack.startswith("すみません"),
    game1418_cross_state and game1418_cross_ack == "はい。",
    game1418_nofire_state,
))
print("game1418_countunit_correction_ok:", game1418_ok)

'''
assert anchor in text
text = text.replace(anchor, fixture + anchor, 1)
import re
m = re.search(r'    "game1417[^"]*": game1417_ok,\n', text)
assert m, "game1417 summary entry missing"
text = text[:m.end()] + '    "game1418_countunit_correction_ok": game1418_ok,\n' + text[m.end():]
p.write_text(text)
print("fixture ok")
