from pathlib import Path
p = Path('test_server_event_memory.py')
src = p.read_text()
fixture = '''# game1399: `昼間`/`夜間` time nouns — built on a daypart morpheme like the protected
# `昼下がり`/`夜更け` class. unprotected the strip ate 昼/夜 and the leftover 間 corrupted
# into a fake object (`今日間を泳いだ` nonsense) or broken surface (`今日間に泳いだ`).
# protection keeps the vague within-day noun in the surface (same as 昼下がり)
game1399_ok = all((
    srv.parse_event_write("昼間泳いだ") == ("泳ぎ", "昼間泳いだ"),
    srv.parse_event_write("昼間に泳いだ") == ("泳ぎ", "昼間に泳いだ"),
    srv.parse_event_write("夜間泳いだ") == ("泳ぎ", "夜間泳いだ"),
    srv.parse_event_write("昨日昼間泳いだ") is None or srv.parse_event_write("昨日昼間泳いだ")[1].startswith("昨日"),
    srv.parse_event_write("昼泳いだ") == ("泳ぎ", "今日泳いだ"),
))

game1228_ok = all(('''
old = 'game1228_ok = all(('
idx = src.find(old)
assert idx > 0
src = src[:idx] + fixture + src[idx+len(old):]
old2 = '    "game1398_vague_era_time_ok": game1398_ok,'
assert old2 in src
src = src.replace(old2, old2 + '\n    "game1399_daytime_noun_ok": game1399_ok,', 1)
p.write_text(src)
print('fixture added')
compile(src, 'test_server_event_memory.py', 'exec')
print('compiles')
