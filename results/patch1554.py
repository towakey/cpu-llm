src = open('memory_server.py').read()
old = '''def is_future_time_word(time_word):
    canonical_time = canonical_time_word(time_word)
    return canonical_time in ("明日", "明後日", "来週末", "来週", "来月", "再来週", "再来月") or bool(re.fullmatch(r"[0-9]+日後", canonical_time)) or bool(re.fullmatch(r"[0-9]+週間後", canonical_time))
'''
assert src.count(old) == 1
new = '''def is_future_time_word(time_word):
    canonical_time = canonical_time_word(time_word)
    if canonical_time in ("明日", "明後日", "来週末", "来週", "来月", "再来週", "再来月") or bool(re.fullmatch(r"[0-9]+日後", canonical_time)) or bool(re.fullmatch(r"[0-9]+週間後", canonical_time)):
        return True
    # explicit-year forms are unambiguously future-directed when ahead: the explicit year
    # leaves no directional ambiguity (unlike bare month-day, which past writes re-infer
    # backward). covers full digit dates (incl. year+holiday canonical output), year+month
    # compounds and explicit future year words — without this, past-tense writes like
    # `来年の1月にケーキを食べた` / `2027年5月1日にケーキを食べた` were accepted tense lies
    if canonical_time in ("来年", "明年", "再来年"):
        return True
    if re.fullmatch(r"(?:再来年|来年|明年)の[0-9]{1,2}月に?", canonical_time):
        return True
    year_date = re.fullmatch(r"([0-9]{4})年([0-9]{1,2})月([0-9]{1,2})日(?:に|は)?", canonical_time)
    if year_date:
        try:
            return date(int(year_date.group(1)), int(year_date.group(2)), int(year_date.group(3))) > current_date()
        except ValueError:
            return False
    return False
'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied')
