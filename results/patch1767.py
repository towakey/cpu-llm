src = open('memory_server.py').read()
wave = '''    # #1767: すぎた excess series — 食べすぎた/飲みすぎた very high frequency casual
    # (kanji parses natively). unambiguous collocations. ねぼう/ちこく noun unification
    content = content.replace("たべすぎた", "食べすぎた")
    content = content.replace("のみすぎた", "飲みすぎた")
    content = content.replace("ねぼう", "寝坊")
    content = content.replace("ちこく", "遅刻")
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1767 applied')
