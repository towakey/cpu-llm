"""#1466: はじめて+time black hole — apply after battery225 completes.

root cause: the topic-は strip `^(TIME)(?:は(?!やく|やい))?` consumes the は of
はじめて after a time word (`昨日はじめて泳いだ` → `昨日` + `じめて泳いだ` → black hole).
kanji 初めて has no leading は so it never hit this. extend the lookahead.
"""
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = 'time_match = re.match(r"^(" + EVENT_TIME_PATTERN + r")(?:は(?!やく|やい))?[、]?", text)'
new = 'time_match = re.match(r"^(" + EVENT_TIME_PATTERN + r")(?:は(?!やく|やい|じめて))?[、]?", text)'
assert text.count(old) == 1, f"count {text.count(old)}"
text = text.replace(old, new, 1)
p.write_text(text)
print("patch1466 applied")
