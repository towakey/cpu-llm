from pathlib import Path
path = Path("test_server_event_memory.py")
text = path.read_text(encoding="utf-8")
old = '''post("土曜は彼氏とドライブの予定")
game728_echo = post("土曜は何をする？")
game728_echo2 = post("土曜の予定は？")
game728_echo3 = post("土曜は空いてる？")
game728_ok = (
    srv.parse_event_write("土曜は彼氏とドライブの予定") is not None
'''
new = '''# explicit rare date — bare 土曜 resolves onto the suite's crowded movement-test saturday,
# where the availability answer compresses to a count and this fixture becomes date-dependent
post("7月23日は彼氏とドライブの予定")
game728_echo = post("7月23日は何をする？")
game728_echo2 = post("7月23日の予定は？")
game728_echo3 = post("7月23日は空いてる？")
game728_ok = (
    srv.parse_event_write("7月23日は彼氏とドライブの予定") is not None
'''
if old not in text:
    raise SystemExit("anchor not found")
path.write_text(text.replace(old, new, 1), encoding="utf-8")
