src = open('memory_server.py').read()
# hoist the sorted table out of the per-write loop (micro-perf: sorted() ran 2x per write)
old = '''EVENT_HIRAGANA_WEEKDAY_ALIASES = {'''
assert src.count(old) == 1
new = '''HIRAGANA_DROP_WO_TO_KANJI_SORTED = sorted(HIRAGANA_DROP_WO_TO_KANJI.items(), key=lambda kv: -len(kv[0]))


EVENT_HIRAGANA_WEEKDAY_ALIASES = {'''
src = src.replace(old, new, 1)
cnt = src.count('sorted(HIRAGANA_DROP_WO_TO_KANJI.items(), key=lambda kv: -len(kv[0]))')
print('inline occurrences after hoist:', cnt)
src = src.replace('for hira, kanji in sorted(HIRAGANA_DROP_WO_TO_KANJI.items(), key=lambda kv: -len(kv[0])):', 'for hira, kanji in HIRAGANA_DROP_WO_TO_KANJI_SORTED:')
open('memory_server.py','w').write(src)
print('applied1589')
