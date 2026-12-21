src = open('memory_server.py').read()

old_pat = 'EVENT_TIME_PATTERN = "(?:(?:お)?正月の間に|(?:お)?正月の[1-3]日に|(?:再来年|来年|明年|今年|去年|一昨年)の[0-9]{1,2}月に|'
assert src.count(old_pat) == 1
new_pat = 'EVENT_TIME_PATTERN = "(?:(?:お)?正月の間に|(?:お)?正月の[1-3]日に|(?:再来年|来年|明年|今年|去年|一昨年)の(?:クリスマスイブ|クリスマス|大晦日|元日|元旦|バレンタインデー|バレンタイン|ホワイトデー|ハロウィン)(?:に)?|(?:再来年|来年|明年|今年|去年|一昨年)の[0-9]{1,2}月に|'
src = src.replace(old_pat, new_pat)

old_canon = '''    if time_word == "ハロウィン":
        return "10月31日"
'''
assert src.count(old_canon) == 1
new_canon = '''    if time_word == "ハロウィン":
        return "10月31日"
    # year+holiday compounds resolve to exact calendar dates — the year word is explicit
    # so there is no directional ambiguity, and the digit rewrite is uniform with the
    # bare-holiday canonicalization above
    year_holiday = re.fullmatch(r"(再来年|来年|明年|今年|去年|一昨年)の(クリスマスイブ|クリスマス|大晦日|元日|元旦|バレンタインデー|バレンタイン|ホワイトデー|ハロウィン)(?:に)?", time_word)
    if year_holiday:
        yh_year = current_date().year + {"一昨年": -2, "去年": -1, "今年": 0, "来年": 1, "明年": 1, "再来年": 2}[year_holiday.group(1)]
        yh_dates = {"クリスマスイブ": (12, 24), "クリスマス": (12, 25), "大晦日": (12, 31),
                    "元日": (1, 1), "元旦": (1, 1), "バレンタインデー": (2, 14), "バレンタイン": (2, 14),
                    "ホワイトデー": (3, 14), "ハロウィン": (10, 31)}
        yh_month, yh_day = yh_dates[year_holiday.group(2)]
        return str(yh_year) + "年" + str(yh_month) + "月" + str(yh_day) + "日"
'''
src = src.replace(old_canon, new_canon)
open('memory_server.py','w').write(src)
print('applied')
