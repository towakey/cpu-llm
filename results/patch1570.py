src = open('memory_server.py').read()
old = '''    for bad_day in re.finditer(r"(?<![0-9])([0-9]{1,2})月([0-9]{1,2})日", normalized):
        try:
            date(2024, int(bad_day.group(1)), int(bad_day.group(2)))
        except ValueError:
            return None'''
assert src.count(old) == 1
new = old + '''
    # year-aware leap validation (`2025年2月29日`/`今年の2月29日` — 2025/2026 are not leap
    # years): the generic check above validates against leap-year 2024 so feb 29 always
    # passes, but with an explicit year the nonexistent date is a write-ack lie
    year_day = re.search(r"(?:([0-9]{4})年|(一昨年|去年|今年|来年|明年|再来年)の)([0-9]{1,2})月([0-9]{1,2})日", normalized)
    if year_day:
        if year_day.group(1):
            yd_year = int(year_day.group(1))
        else:
            yd_year = current_date().year + {"一昨年": -2, "去年": -1, "今年": 0, "来年": 1, "明年": 1, "再来年": 2}[year_day.group(2)]
        try:
            date(yd_year, int(year_day.group(3)), int(year_day.group(4)))
        except ValueError:
            return None'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1570')
