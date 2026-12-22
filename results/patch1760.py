src = open('memory_server.py').read()
wave = '''    # #1760: おそくまでおきてた — kanji parses natively (遅くまで起きてた), hh None.
    # おそく unambiguous adverb stem; おきてた/おきてる progressive forms unambiguous
    # in context (掟 noun usage is rare and never progressive). desire-past
    # (かえりたかった) is None in BOTH scripts — uniform boundary, excluded
    content = content.replace("おそくまで", "遅くまで")
    content = content.replace("おきてた", "起きてた")
    content = content.replace("おきてる", "起きてる")
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1760 applied')
