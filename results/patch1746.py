src = open('memory_server.py').read()
wave = '''    # #1746: negative verb hh parity — kanji parses these natively: 眠れなかった/
    # 雨降らなかった/夢見なかった. inability negatives (行けなかった/できなかった) are
    # None in BOTH scripts — uniform boundary, not scope. verbatim surface preservation:
    # conversion output matches the kanji input string exactly
    content = content.replace("ねむれなかった", "眠れなかった")
    content = content.replace("ねむれない", "眠れない")
    content = content.replace("あめふらなかった", "雨降らなかった")
    content = content.replace("ゆめみなかった", "夢見なかった")
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1746 applied')
