src = open('memory_server.py').read()
# 1. register 冬至 in EVENT_TIME_WORDS (before 正月 for grouping with holidays)
old = '"ハロウィン", "正月", "お正月"'
assert src.count(old) == 1
src = src.replace(old, '"ハロウィン", "冬至", "正月", "お正月"')
# 2. compound guard alternation
old2 = 're.compile(r"^(クリスマス|お正月|正月|バレンタインデー|バレンタイン|ホワイトデー|ハロウィン)(?="'
assert src.count(old2) == 1
src = src.replace(old2, 're.compile(r"^(クリスマス|お正月|正月|バレンタインデー|バレンタイン|ホワイトデー|ハロウィン|冬至)(?="')
# 3. sentinel length is hardcoded to クリスマス — check parse_event_write uses len(prefix) already yes it does
open('memory_server.py','w').write(src)
print('applied1575')
