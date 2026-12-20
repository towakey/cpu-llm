from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
anchor = '''    if time_word == "今月":
        first = today.replace(day=1)
        month_end = (first + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        return (first.isoformat(), month_end.isoformat())
    return None'''
assert text.count(anchor) == 1, f"anchor count {text.count(anchor)}"
addition = '''    if time_word == "今月":
        first = today.replace(day=1)
        month_end = (first + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        return (first.isoformat(), month_end.isoformat())
    # year scopes (`今年泳いだ？` must not echo a 去年 memory — month/week/day scopes verify
    # but year scope fell back to topic-match echo, a date-mismatch misleading echo)
    if time_word == "今年":
        return (date(today.year, 1, 1).isoformat(), date(today.year, 12, 31).isoformat())
    if time_word == "去年":
        return (date(today.year - 1, 1, 1).isoformat(), date(today.year - 1, 12, 31).isoformat())
    if time_word == "来年":
        return (date(today.year + 1, 1, 1).isoformat(), date(today.year + 1, 12, 31).isoformat())
    if time_word == "一昨年":
        return (date(today.year - 2, 1, 1).isoformat(), date(today.year - 2, 12, 31).isoformat())
    return None'''
text = text.replace(anchor, addition, 1)
p.write_text(text)
print("year scopes added")
