src = open('memory_server.py').read()
# 正月の間に — same residue-scramble class as #1547: 正月 extraction strands の間に.
# `正月の間` IS the same span as 正月 (during-the-first-three-days) — exact meaning, no strengthening
old1 = 'EVENT_TIME_PATTERN = "(?:(?:お)?正月の[1-3]日に|'
assert src.count(old1) == 1
src = src.replace(old1, 'EVENT_TIME_PATTERN = "(?:(?:お)?正月の間に|(?:お)?正月の[1-3]日に|')
old2 = '''    shogatsu_day = re.fullmatch(r"(?:お)?正月の([1-3])日に?", time_word)'''
assert src.count(old2) == 1
src = src.replace(old2, '''    if re.fullmatch(r"(?:お)?正月の間に?", time_word):
        return "正月"
    shogatsu_day = re.fullmatch(r"(?:お)?正月の([1-3])日に?", time_word)''')
open('memory_server.py','w').write(src)
print('applied')
