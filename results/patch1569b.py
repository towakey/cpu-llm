src = open('memory_server.py').read()
old = '''    span = time_range(match.group("time"))
    if not span:
        return None
    start_wd = date.fromisoformat(span[0]).weekday()
    end_wd = date.fromisoformat(span[1]).weekday()'''
assert src.count(old) == 1
new = '''    span = time_range(match.group("time"))
    if not span:
        return None
    # a week-or-longer span covers every weekday — the span answer would be a vacuous
    # tautology (`先週は月曜〜日曜日です`), so the pinned can't-answer stands there
    if (date.fromisoformat(span[1]) - date.fromisoformat(span[0])).days >= 6:
        return None
    start_wd = date.fromisoformat(span[0]).weekday()
    end_wd = date.fromisoformat(span[1]).weekday()'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1569b')
