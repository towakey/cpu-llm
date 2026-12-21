src = open('memory_server.py').read()
old = '''def weekday_query_answer(content):
    match = WEEKDAY_QUERY_RE.fullmatch(content.strip())
    if not match:
        return None
    target = time_target_date(match.group("time"))'''
assert src.count(old) == 1
new = '''def weekday_query_answer(content):
    match = WEEKDAY_QUERY_RE.fullmatch(content.strip())
    if not match:
        return None
    # bare fixed-holiday weekday questions are future-directed (`クリスマスは何曜日？` in
    # December asks about the upcoming one) — the default neutral resolution answers with
    # LAST year's weekday, a calendar lie about the instance the user means. matches the
    # countdown design (absolute_date_for_time future=True). past readings carry explicit
    # だった and route through the past-tense path instead
    target = time_target_date(match.group("time"), future=True)'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1568')
