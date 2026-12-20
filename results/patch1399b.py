from pathlib import Path
p = Path('memory_server.py')
src = p.read_text()

# revert the wrong-direction protection: `昼間`/`夜間` are pure time nouns (daytime/
# nighttime), not daypart-morpheme object compounds like 夜明け/昼下がり. protecting them
# blocked the daypart canonicalization and they fell into the object frames as fake
# objects (`昼間を泳いだ` — same write-ack lying class, new shape)
old = '"明け方", "夕暮れ", "日暮れ", "昼間", "夜間"))'
assert old in src
src = src.replace(old, '"明け方", "夕暮れ", "日暮れ"))', 1)

# correct mechanism: the bare-daypart alternation canonicalizes intra-day leads to 今日
# (pinned design — intra-day precision is dropped: `昼泳いだ`→`今日泳いだ`). longest-first
# so 昼間/夜間 match before bare 昼/夜
old2 = 'bare_daypart = re.match(r"^(?P<dp>午前中|午前|午後|朝|昼|夜中|夜(?!中)|晩|夕方|深夜)(?![に、は]|過ぎ|すぎ|ごろ|頃)(?!(?:[0-9]+|[一二三四五六七八九十]{1,2})時)", normalized)'
assert old2 in src
src = src.replace(old2, 'bare_daypart = re.match(r"^(?P<dp>午前中|午前|午後|昼間|夜間|朝|昼|夜中|夜(?!中)|晩|夕方|深夜)(?![に、は]|過ぎ|すぎ|ごろ|頃)(?!(?:[0-9]+|[一二三四五六七八九十]{1,2})時)", normalized)', 1)

# holiday+中に (`連休中に泳いだ`/`夏休み中に泳いだ`): the bare-holiday strip consumed only the
# headword and the leftover 中に corrupted the surface (`中に泳いだ` — broken, write-ack
# lying). 中に/中 is part of the same fuzzy-span time expression — consume it together.
# `連休に` forms are untouched (the に-lookahead already excludes them — they parse as
# time-marked frames)
old3 = 'bare_holiday = re.match(r"^(?P<hw>ゴールデンウィーク|クリスマス|夏休み|冬休み|春休み|誕生日|正月|連休|年始|年末|お盆|GW)(?![に、は])", normalized)\n    if bare_holiday and not re.match(EVENT_TIME_PATTERN, normalized):\n        normalized = normalized[bare_holiday.end():]'
assert old3 in src
src = src.replace(old3, 'bare_holiday = re.match(r"^(?P<hw>ゴールデンウィーク|クリスマス|夏休み|冬休み|春休み|誕生日|正月|連休|年始|年末|お盆|GW)(?P<hwmid>中に|中)?(?![に、は])", normalized)\n    if bare_holiday and not re.match(EVENT_TIME_PATTERN, normalized):\n        normalized = normalized[bare_holiday.end():]', 1)
p.write_text(src)
print('#1399 patched')
compile(src, 'memory_server.py', 'exec')
print('compiles')
