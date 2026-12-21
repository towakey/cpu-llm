src = open('memory_server.py').read()
old = '''    # invalid clock hour (`25時に`) — hours are 0-23
    for bad_hour in re.finditer(r"(?<![0-9])([0-9]{1,2})時", normalized):
        if int(bad_hour.group(1)) > 23:
            return None
'''
assert src.count(old) == 1
new = '''    # invalid clock hour (`25時に`) — hours are 0-23
    for bad_hour in re.finditer(r"(?<![0-9])([0-9]{1,2})時", normalized):
        if int(bad_hour.group(1)) > 23:
            return None
    # invalid bare day-of-month (`32日に`/`0日に`) — relative forms (`32日後`/`32日前`) carry
    # 後/前 and never match this pattern, and a month-qualified day is already covered above
    for bad_bare_day in re.finditer(r"(?<![0-9月])([0-9]{1,2})日に", normalized):
        if not (1 <= int(bad_bare_day.group(1)) <= 31):
            return None
'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1564')
