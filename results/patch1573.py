src = open('memory_server.py').read()
old_alt = "週末|今週末|来週末|クリスマスイブ"
cnt = src.count(old_alt)
assert cnt == 3, cnt
src = src.replace(old_alt, "[月火水木金土日]曜日|週末|今週末|来週末|クリスマスイブ")
old = '''    if target_word.endswith("週末"):'''
assert src.count(old) == 1
new = '''    if re.fullmatch(r"[月火水木金土日]曜日", target_word):
        # bare weekday countdown (`金曜日まであと何日？`): next-occurrence arithmetic —
        # future-directed like every other bare-weekday reading in the system
        wd = JAPANESE_WEEKDAYS.index(target_word[0])
        target = current_date() + timedelta(days=(wd - current_date().weekday()) % 7)
    elif target_word.endswith("週末"):'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1573')
