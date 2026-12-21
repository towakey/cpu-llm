src = open('memory_server.py').read()
old = '''    for bad_month in re.finditer(r"(?<![0-9])([0-9]{1,2})月", normalized):
        if not (1 <= int(bad_month.group(1)) <= 12):
            return None
'''
assert src.count(old) == 1
new = '''    for bad_month in re.finditer(r"(?<![0-9])([0-9]{1,2})月", normalized):
        if not (1 <= int(bad_month.group(1)) <= 12):
            return None
    # invalid day-of-month (`2月30日`/`4月31日`/`1月32日`/`12月0日`) — same write-ack noise
    # class as invalid months. validated through a leap-year date constructor so `2月29日`
    # stays valid
    for bad_day in re.finditer(r"(?<![0-9])([0-9]{1,2})月([0-9]{1,2})日", normalized):
        try:
            date(2024, int(bad_day.group(1)), int(bad_day.group(2)))
        except ValueError:
            return None
    # invalid clock hour (`25時に`) — hours are 0-23
    for bad_hour in re.finditer(r"(?<![0-9])([0-9]{1,2})時", normalized):
        if int(bad_hour.group(1)) > 23:
            return None
'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1563')
