src = open('memory_server.py').read()
old = '''    target = time_target_date(match.group("time"), future=True)
    if not target:
        return None
    weekday = JAPANESE_WEEKDAYS[date.fromisoformat(target).weekday()]
    return match.group("time") + "は" + weekday + "曜日です。"'''
assert src.count(old) == 1
new = '''    target = time_target_date(match.group("time"), future=True)
    if target:
        weekday = JAPANESE_WEEKDAYS[date.fromisoformat(target).weekday()]
        return match.group("time") + "は" + weekday + "曜日です。"
    # fuzzy-range time words (正月 — the same span design as the memory-led topic path):
    # a single-weekday answer would be strengthening, but the weekday SPAN is exact
    span = time_range(match.group("time"))
    if not span:
        return None
    start_wd = date.fromisoformat(span[0]).weekday()
    end_wd = date.fromisoformat(span[1]).weekday()
    if start_wd == end_wd:
        return match.group("time") + "は" + JAPANESE_WEEKDAYS[start_wd] + "曜日です。"
    return match.group("time") + "は" + JAPANESE_WEEKDAYS[start_wd] + "曜〜" + JAPANESE_WEEKDAYS[end_wd] + "曜日です。"'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1569')
