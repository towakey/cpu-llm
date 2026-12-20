from pathlib import Path
p = Path('memory_server.py')
src = p.read_text()

# import datetime for hour/minute-exact ago resolution
old_imp = 'from datetime import date, timedelta'
assert old_imp in src
src = src.replace(old_imp, 'from datetime import date, datetime, timedelta', 1)

# 1. EVENT_TIME_PATTERN: intra-day ago words — same inversion family as #1394
old_pat = r"|[0-9]+週間前|[一二三四五六七八九十]週間前|[0-9]+ヶ月前|[一二三四五六七八九十]ヶ月前|[0-9]+年前|[一二三四五六七八九十]年前|半年前|"
new_pat = r"|[0-9]+週間前|[一二三四五六七八九十]週間前|[0-9]+ヶ月前|[一二三四五六七八九十]ヶ月前|[0-9]+年前|[一二三四五六七八九十]年前|半年前|[0-9]+時間前|[一二三四五六七八九十]時間前|[0-9]+分前|[一二三四五六七八九十]分前|"
assert old_pat in src, 'pattern anchor missing'
src = src.replace(old_pat, new_pat, 1)

# 2. canonical: kanji numerals
old_canon = '''    ago_year = re.fullmatch(r"(?P<count>[0-9]+|[一二三四五六七八九十])年前", time_word)
    if ago_year:
        return str(parse_count_text(ago_year.group("count"))) + "年前"'''
new_canon = '''    ago_year = re.fullmatch(r"(?P<count>[0-9]+|[一二三四五六七八九十])年前", time_word)
    if ago_year:
        return str(parse_count_text(ago_year.group("count"))) + "年前"
    ago_hour = re.fullmatch(r"(?P<count>[0-9]+|[一二三四五六七八九十])時間前", time_word)
    if ago_hour:
        return str(parse_count_text(ago_hour.group("count"))) + "時間前"
    ago_minute = re.fullmatch(r"(?P<count>[0-9]+|[一二三四五六七八九十])分前", time_word)
    if ago_minute:
        return str(parse_count_text(ago_minute.group("count"))) + "分前"'''
assert old_canon in src, 'canon anchor missing'
src = src.replace(old_canon, new_canon, 1)

# 3. time_target_date: exact datetime arithmetic — hours/minutes ago can cross midnight,
# so the date is genuinely time-of-day dependent; day granularity would misdate
old_cal = '''        if month_count:
            today = current_date()
            month_index = today.year * 12 + (today.month - 1) - month_count
            year, month = month_index // 12, month_index % 12 + 1
            month_end = (date(year, month, 1) + timedelta(days=32)).replace(day=1) - timedelta(days=1)
            day = min(today.day, month_end.day)
            return date(year, month, day).isoformat()'''
new_cal = '''        if month_count:
            today = current_date()
            month_index = today.year * 12 + (today.month - 1) - month_count
            year, month = month_index // 12, month_index % 12 + 1
            month_end = (date(year, month, 1) + timedelta(days=32)).replace(day=1) - timedelta(days=1)
            day = min(today.day, month_end.day)
            return date(year, month, day).isoformat()
        ago_hours = re.fullmatch(r"([0-9]+)時間前", canonical_time)
        if ago_hours:
            return (datetime.now() - timedelta(hours=int(ago_hours.group(1)))).date().isoformat()
        ago_minutes = re.fullmatch(r"([0-9]+)分前", canonical_time)
        if ago_minutes:
            return (datetime.now() - timedelta(minutes=int(ago_minutes.group(1)))).date().isoformat()'''
assert old_cal in src, 'cal anchor missing'
src = src.replace(old_cal, new_cal, 1)

p.write_text(src)
print('#1395 patched')
