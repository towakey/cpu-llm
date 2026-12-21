import re as _re
src = open('memory_server.py').read()
# 1. fuzz variants + 正月 targets in DAYS_UNTIL_QUERY_RE
old_re = '''DAYS_UNTIL_QUERY_RE = re.compile(r"^(?:(?P<target>週末|今週末|来週末|クリスマスイブ|クリスマス|ハロウィン|バレンタインデー|バレンタイン|ホワイトデー|大晦日|(?:[0-9]{4}年)?[0-9]{1,2}月[0-9]{1,2}日)(?:まで)?あと何日|あと何日で(?P<target2>週末|今週末|来週末|クリスマスイブ|クリスマス|ハロウィン|バレンタインデー|バレンタイン|ホワイトデー|大晦日|(?:[0-9]{4}年)?[0-9]{1,2}月[0-9]{1,2}日))(?:ですか)?[?？]?$")'''
assert src.count(old_re) == 1
new_re = '''DAYS_UNTIL_QUERY_RE = re.compile(r"^(?:(?P<target>週末|今週末|来週末|クリスマスイブ|クリスマス|ハロウィン|バレンタインデー|バレンタイン|ホワイトデー|大晦日|お正月|正月|(?:[0-9]{4}年)?[0-9]{1,2}月[0-9]{1,2}日)(?:まで)?あと何日(?:ぐらい|くらい)?|あと何日(?:ぐらい|くらい)?で(?P<target2>週末|今週末|来週末|クリスマスイブ|クリスマス|ハロウィン|バレンタインデー|バレンタイン|ホワイトデー|大晦日|お正月|正月|(?:[0-9]{4}年)?[0-9]{1,2}月[0-9]{1,2}日))(?:ですか)?[?？]?$")'''
src = src.replace(old_re, new_re)
# 2. span answer for fuzzy-range targets (正月) in days_until_query_answer
old_consumer = """    if target_word.endswith("週末"):
        date_range = time_range("今週末" if target_word == "週末" else target_word)
        if not date_range:
            return None
        target = date.fromisoformat(date_range[0])
    else:"""
assert src.count(old_consumer) == 1
new_consumer = """    if target_word.endswith("週末"):
        date_range = time_range("今週末" if target_word == "週末" else target_word)
        if not date_range:
            return None
        target = date.fromisoformat(date_range[0])
    elif target_word in ("正月", "お正月"):
        # 正月 is a fuzzy range (三が日), not an exact date: the span answer preserves the
        # user's own vagueness truthfully — same design as the memory-led countdown spans
        span = time_range(target_word)
        if not span:
            return None
        starts = (date.fromisoformat(span[0]) - current_date()).days
        ends = (date.fromisoformat(span[1]) - current_date()).days
        if ends < 0:
            return None
        if starts <= 0:
            return target_word + "は今です。"
        if starts == ends:
            return target_word + "まであと" + str(starts) + "日です。"
        return target_word + "まであと" + str(starts) + "〜" + str(ends) + "日です。"
    else:"""
src = src.replace(old_consumer, new_consumer)
open('memory_server.py','w').write(src)
print('applied')
