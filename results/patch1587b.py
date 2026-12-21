src = open('memory_server.py').read()
# 1. alias handles particle suffixes: transform prefix then let kanji machinery resolve
old = '''    time_word = EVENT_HIRAGANA_WEEKDAY_ALIASES.get(time_word, time_word)'''
assert src.count(old) == 1
new = '''    if time_word in EVENT_HIRAGANA_WEEKDAY_ALIASES:
        time_word = EVENT_HIRAGANA_WEEKDAY_ALIASES[time_word]
    else:
        for hira_weekday, kanji_weekday in EVENT_HIRAGANA_WEEKDAY_ALIASES.items():
            if time_word.startswith(hira_weekday + "に") or time_word.startswith(hira_weekday + "は") or time_word.startswith(hira_weekday + "の"):
                time_word = kanji_weekday + time_word[len(hira_weekday):]
                break'''
src = src.replace(old, new)
# 2. weekday regex branch consumes hiragana variants with their に/は particle
old2 = '''[月火水木金土日]曜日?(?:(?:の(?:午前中|午前|午後|朝|昼|夜|夕方|晩))(?:に|は)?|(?:に|は))'''
assert src.count(old2) == 1
new2 = '''(?:[月火水木金土日]曜日?|げつようび|かようび|すいようび|もくようび|きんようび|どようび|にちようび)(?:(?:の(?:午前中|午前|午後|朝|昼|夜|夕方|晩))(?:に|は)?|(?:に|は))'''
src = src.replace(old2, new2)
open('memory_server.py','w').write(src)
print('applied1587b')
