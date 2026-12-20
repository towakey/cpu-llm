# game1413 fixture: try-form てみた strip coverage + correction compose + pins
from pathlib import Path
p = Path("test_server_event_memory.py")
text = p.read_text()
anchor = "game1228_ok = all(("
fixture = '''#1413 try-form てみた/でみた strip — the trial nuance is an adjunct; the core action did
# occur (same entailment contract as てきた/ておいた). one normalization closes the write
# honest-None gap (intransitive/movement), the correction pairing corruption (aspect surface
# blocked action matching) and the exact-form query denial. negative/future/conditional
# forms stay untouched — they do not entail the plain event
import copy as _copy1413
game1413_saved_index = _copy1413.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
game1413_intrans_write = post("昨日泳いでみた")
game1413_intrans_state = srv.experience_index.get("泳ぎ") == ["昨日泳いだ"]
game1413_intrans_exact = post("昨日泳いだ？")
game1413_intrans_tryquery = post("昨日泳いでみた？")
game1413_intrans_recall = post("泳ぎの経験は？")
game1413_correction_ack = post("いや、2時間泳いだ")
game1413_correction_state = srv.experience_index.get("泳ぎ") == ["昨日2時間泳いだ"]
game1413_correction_recall = post("泳ぎの経験は？")
srv.experience_index.clear()
game1413_soundchange_write = post("昨日遊んでみた")
game1413_soundchange_state = srv.experience_index.get("遊び") == ["昨日遊んだ"]
srv.experience_index.clear()
game1413_object_write = post("昨日本を読んでみた")
game1413_object_state = srv.experience_index.get("本") == ["昨日本を読んだ"]
game1413_object_exact = post("昨日読んだ？")
srv.experience_index.clear()
game1413_movement_write = post("昨日計測館に行ってみた")
game1413_movement_state = srv.experience_index.get("計測館") == ["昨日計測館に行った"]
srv.experience_index.clear()
game1413_polite_write = post("昨日泳いでみました")
game1413_polite_state = srv.experience_index.get("泳ぎ") == ["昨日泳いだ"]
srv.experience_index.clear()
game1413_negative_ack = post("昨日泳いでみなかった")
game1413_negative_state = not srv.experience_index
srv.experience_index.clear()
game1413_parse_ok = all((
    srv.parse_event_write("昨日泳いでみた") == ("泳ぎ", "昨日泳いだ"),
    srv.parse_event_write("昨日遊んでみた") == ("遊び", "昨日遊んだ"),
    srv.parse_event_write("昨日泳いでみなかった") is None,
    srv.parse_event_write("明日泳いでみる") is None,
))
srv.experience_index.clear()
srv.experience_index.update(game1413_saved_index)
game1413_ok = (
    game1413_parse_ok
    and game1413_intrans_state and game1413_correction_state
    and game1413_soundchange_state and game1413_object_state and game1413_movement_state and game1413_polite_state
    and game1413_negative_state
    and game1413_intrans_write == "はい。" and game1413_intrans_exact == "昨日泳いだ。" and game1413_intrans_tryquery == "昨日泳いだ。"
    and game1413_correction_ack == "はい。" and game1413_correction_recall == "昨日2時間泳いだ。"
    and game1413_object_exact == "昨日本を読んだ。"
    and game1413_negative_ack.startswith("すみません")
)
print("game1413_tryform_strip_ok:", game1413_ok)

'''
assert anchor in text
text = text.replace(anchor, fixture + anchor, 1)
# register in summary dict
sumanchor = '    "game1412'
assert sumanchor not in text
# insert after game1411 summary entry
import re
m = re.search(r'    "game1411[^"]*": game1411_ok,\n', text)
assert m
text = text[:m.end()] + '    "game1413_tryform_strip_ok": game1413_ok,\n' + text[m.end():]
p.write_text(text)
print("fixture ok")
