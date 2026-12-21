src = open('memory_server.py').read()
old = 'DAYS_UNTIL_QUERY_RE = re.compile(r"^(?:(?P<target>週末|今週末|来週末|クリスマスイブ|クリスマス|ハロウィン|バレンタインデー|バレンタイン|ホワイトデー|大晦日|元日|元旦|お正月|正月|(?:[0-9]{4}年)?[0-9]{1,2}月[0-9]{1,2}日)(?:まで)?あと何日(?:ぐらい|くらい)?|あと何日(?:ぐらい|くらい)?で(?P<target2>週末|今週末|来週末|クリスマスイブ|クリスマス|ハロウィン|バレンタインデー|バレンタイン|ホワイトデー|大晦日|元日|元旦|お正月|正月|(?:[0-9]{4}年)?[0-9]{1,2}月[0-9]{1,2}日))(?:ですか)?[?？]?$")'
assert src.count(old) == 1, src.count(old)
new = 'DAYS_UNTIL_QUERY_RE = re.compile(r"^(?:(?P<target>週末|今週末|来週末|クリスマスイブ|クリスマス|ハロウィン|バレンタインデー|バレンタイン|ホワイトデー|大晦日|元日|元旦|お正月|正月|(?:[0-9]{4}年)?[0-9]{1,2}月[0-9]{1,2}日)(?:は|って)?(?:まで)?あと何日(?:ぐらい|くらい|どれくらい|どのくらい)?(?:だっけ)?|あと何日(?:ぐらい|くらい|どれくらい|どのくらい)?(?:だっけ)?で(?P<target2>週末|今週末|来週末|クリスマスイブ|クリスマス|ハロウィン|バレンタインデー|バレンタイン|ホワイトデー|大晦日|元日|元旦|お正月|正月|(?:[0-9]{4}年)?[0-9]{1,2}月[0-9]{1,2}日)|(?P<target3>週末|今週末|来週末|クリスマスイブ|クリスマス|ハロウィン|バレンタインデー|バレンタイン|ホワイトデー|大晦日|元日|元旦|お正月|正月|(?:[0-9]{4}年)?[0-9]{1,2}月[0-9]{1,2}日)まであと?何日(?:ぐらい|くらい)?(?:だっけ)?)(?:ですか)?[?？]?$")'
src = src.replace(old, new)
old2 = '    target_word = match.group("target") or match.group("target2")'
assert src.count(old2) == 1
src = src.replace(old2, '    target_word = match.group("target") or match.group("target2") or match.group("target3")')
old3 = """def days_until_query_answer(content):
    # pure calendar arithmetic: no memory access, so the answer is exact by construction
    match = DAYS_UNTIL_QUERY_RE.fullmatch(content.strip())
    if not match:
        return None"""
assert src.count(old3) == 1
new3 = """def days_until_query_answer(content):
    # pure calendar arithmetic: no memory access, so the answer is exact by construction
    stripped_q = content.strip()
    if re.fullmatch(r"今年(?:は|も)?あと何日(?:ぐらい|くらい)?(?:ですか)?[?？]?", stripped_q):
        today = current_date()
        remaining = (date(today.year, 12, 31) - today).days
        return "今年もあと" + str(remaining) + "日です。"
    match = DAYS_UNTIL_QUERY_RE.fullmatch(stripped_q)
    if not match:
        return None"""
src = src.replace(old3, new3)
open('memory_server.py','w').write(src)
print('applied')
