src = open('memory_server.py').read()
wave = '''    # #1769: digit+にちまえ time expression — hh input `3にちまえになべたべた` inverted
    # to `まえに鍋を3日食べた` (semantic corruption — "for 3 days" vs "3 days ago",
    # write-ack lying). kanji parses 3日前 natively. digit-anchored regex key —
    # unambiguous temporal construction
    content = re.sub(r"([0-9０-９一二三四五六七八九十]+)にちまえ", r"\\g<1>日前", content)
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1769 applied')
