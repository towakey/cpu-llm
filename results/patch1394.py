from pathlib import Path
p = Path('memory_server.py')
src = p.read_text()

# 1. EVENT_TIME_PATTERN: ago-duration time words (weeks/months/years). the asymmetric
# pattern had N週間後 but no ago-forms — `2週間前走った` scrambled into the catastrophic
# inversion `前を2週間走った` (write-ack lying). month/year arithmetic is calendar-exact
# below — no day-count approximation (truthfulness)
old_pat = r"|[0-9]+日前|[一二三四五六七八九十]日前|[0-9]+日後|[一二三四五六七八九十]日後|[0-9]+週間後|[一二三四五六七八九十]週間後|"
new_pat = r"|[0-9]+日前|[一二三四五六七八九十]日前|[0-9]+日後|[一二三四五六七八九十]日後|[0-9]+週間後|[一二三四五六七八九十]週間後|[0-9]+週間前|[一二三四五六七八九十]週間前|[0-9]+ヶ月前|[一二三四五六七八九十]ヶ月前|[0-9]+年前|[一二三四五六七八九十]年前|半年前|"
assert old_pat in src, 'time pattern anchor missing'
src = src.replace(old_pat, new_pat, 1)

# 2. canonical_time_word: kanji-numeral normalization mirroring 日前
old_canon = '''    future_week = re.fullmatch(r"(?P<count>[0-9]+|[一二三四五六七八九十])週間後", time_word)
    if future_week:
        return str(parse_count_text(future_week.group("count"))) + "週間後"'''
new_canon = '''    future_week = re.fullmatch(r"(?P<count>[0-9]+|[一二三四五六七八九十])週間後", time_word)
    if future_week:
        return str(parse_count_text(future_week.group("count"))) + "週間後"
    ago_week = re.fullmatch(r"(?P<count>[0-9]+|[一二三四五六七八九十])週間前", time_word)
    if ago_week:
        return str(parse_count_text(ago_week.group("count"))) + "週間前"
    ago_month = re.fullmatch(r"(?P<count>[0-9]+|[一二三四五六七八九十])ヶ月前", time_word)
    if ago_month:
        return str(parse_count_text(ago_month.group("count"))) + "ヶ月前"
    ago_year = re.fullmatch(r"(?P<count>[0-9]+|[一二三四五六七八九十])年前", time_word)
    if ago_year:
        return str(parse_count_text(ago_year.group("count"))) + "年前"'''
assert old_canon in src, 'canon anchor missing'
src = src.replace(old_canon, new_canon, 1)

# 3. day_offset: weeks-ago are exact day counts (7N); months/years are calendar arithmetic
# handled in time_target_date, so day_offset must NOT claim them (returning None there
# would kill resolution — leave them unmatched here)
old_off = '''    future_week = re.fullmatch(r"([0-9]+)週間後", time_word)
    if future_week:
        return -7 * int(future_week.group(1))
    return None'''
new_off = '''    future_week = re.fullmatch(r"([0-9]+)週間後", time_word)
    if future_week:
        return -7 * int(future_week.group(1))
    ago_week_off = re.fullmatch(r"([0-9]+)週間前", time_word)
    if ago_week_off:
        return 7 * int(ago_week_off.group(1))
    return None'''
assert old_off in src, 'offset anchor missing'
src = src.replace(old_off, new_off, 1)

# 4. time_target_date: calendar-exact month/year subtraction before the day-offset fallback.
# month clamp: Jan 31 minus one month is Feb 28/29 — the target month simply has fewer days
old_ttd = '''def time_target_date(time_word, future=False):
    canonical_time = canonical_time_word(time_word, future=future)
    absolute = absolute_date_for_time(canonical_time, future=future)
    if absolute:
        return absolute
    offset = day_offset(canonical_time)
    if offset is None:
        return None
    return (current_date() - timedelta(days=offset)).isoformat()'''
new_ttd = '''def time_target_date(time_word, future=False):
    canonical_time = canonical_time_word(time_word, future=future)
    absolute = absolute_date_for_time(canonical_time, future=future)
    if absolute:
        return absolute
    if not future:
        ago_months = re.fullmatch(r"([0-9]+)ヶ月前", canonical_time)
        ago_years = re.fullmatch(r"([0-9]+)年前", canonical_time)
        month_count = int(ago_months.group(1)) if ago_months else (6 if canonical_time == "半年前" else 0)
        if ago_years:
            month_count = 12 * int(ago_years.group(1))
        if month_count:
            today = current_date()
            month_index = today.year * 12 + (today.month - 1) - month_count
            year, month = month_index // 12, month_index % 12 + 1
            month_end = (date(year, month, 1) + timedelta(days=32)).replace(day=1) - timedelta(days=1)
            day = min(today.day, month_end.day)
            return date(year, month, day).isoformat()
    offset = day_offset(canonical_time)
    if offset is None:
        return None
    return (current_date() - timedelta(days=offset)).isoformat()'''
assert old_ttd in src, 'ttd anchor missing'
src = src.replace(old_ttd, new_ttd, 1)

p.write_text(src)
print('#1394 patched')
