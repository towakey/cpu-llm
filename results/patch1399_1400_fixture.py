from pathlib import Path
p = Path('test_server_event_memory.py')
src = p.read_text()
fixture = '''# game1399: `昼間`/`夜間` bare leads + holiday `〜中に` — `昼間泳いだ` corrupted into a fake
# object (`昼間を泳いだ`) or broken surface (`今日間に泳いだ`); `連休中に泳いだ` dropped the
# headword leaving `中に泳いだ`. bare 昼間/夜間 now ride the pinned daypart
# canonicalization (→今日, intra-day precision dropped by design); holiday 中に/中 is part
# of the fuzzy-span expression and strips with it. `昼間に`/`夜間に` delimited forms stay
# honest-None (the loose 昼-eat mangled 間に mid-surface — honest beats corrupt)
game1399_ok = all((
    srv.parse_event_write("昼間泳いだ") == ("泳ぎ", "今日泳いだ"),
    srv.parse_event_write("夜間泳いだ") == ("泳ぎ", "今日泳いだ"),
    srv.parse_event_write("連休中に泳いだ") == ("泳ぎ", "泳いだ"),
    srv.parse_event_write("夏休み中に泳いだ") == ("泳ぎ", "泳いだ"),
    srv.parse_event_write("GW中に泳いだ") == ("泳ぎ", "泳いだ"),
    srv.parse_event_write("昼間に泳いだ") is None,
    srv.parse_event_write("昼寝した") == ("昼寝", "昼寝した"),
    srv.parse_event_write("連休ひまわり見た") == ("ひまわり", "ひまわりを見た"),
    srv.parse_event_write("連休に泳いだ") == ("泳ぎ", "連休に泳いだ"),
))

# game1400: vague-time verb-change correction — `子供の頃泳いだ` + `いや、走った` acked while
# the original survived and the input wrote timeless beside it (the #1276 class in undated
# shape — vague events carry no dates and every pairing gate required exactly one). zero
# dates IS unambiguous (one undated instance) and the rewrite machinery is surface-based,
# so the five verb-change-family gates relaxed from `== 1` to `<= 1`
import copy as _copy1400
game1400_saved_index = _copy1400.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
game1400_w1 = post("子供の頃泳いだ")
game1400_c1 = post("いや、走った")
game1400_state1 = srv.experience_index.get("泳ぎ") is None and srv.experience_index.get("走り") == ["子供の頃走った"]
game1400_w2 = post("学生時代映画を見た")
game1400_c2 = post("いや、泳いだ")
game1400_state2 = srv.experience_index.get("映画") is None and srv.experience_index.get("泳ぎ") == ["学生時代泳いだ"]
game1400_w3 = post("昔々計測館に行った")
game1400_c3 = post("いや、走った")
game1400_state3 = srv.experience_index.get("計測館") is None and srv.experience_index.get("走り") == ["昔々走った"]
game1400_q = post("子供の頃何をした？")
srv.experience_index.clear()
srv.experience_index.update(game1400_saved_index)
game1400_ok = all((
    game1400_state1,
    game1400_state2,
    game1400_state3,
    "子供の頃走った" in game1400_q,
))
assert isinstance(game1399_ok, bool)
print("game1399_daytime_holiday_ok:", game1399_ok)
assert isinstance(game1400_ok, bool)
print("game1400_vague_time_correction_ok:", game1400_ok)

game1228_ok = all(('''
old = 'game1228_ok = all(('
idx = src.find(old)
assert idx > 0
src = src[:idx] + fixture + src[idx+len(old):]
old2 = '    "game1398_vague_era_time_ok": game1398_ok,'
assert old2 in src
src = src.replace(old2, old2 + '\n    "game1399_daytime_holiday_ok": game1399_ok,\n    "game1400_vague_time_correction_ok": game1400_ok,', 1)
p.write_text(src)
print('fixtures added')
compile(src, 'test_server_event_memory.py', 'exec')
print('compiles')
