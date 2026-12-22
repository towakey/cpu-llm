src = open('memory_server.py').read()
wave = '''    # #1742: こまった/はっぴょう parity — kanji parses both natively. のんびりした is
    # broken in BOTH scripts (leading-の strip, uniform corruption — documented separately,
    # not conversion-fixable since kanji input is identical)
    content = content.replace("はっぴょうがあった", "発表があった")
    content = content.replace("はっぴょうした", "発表した")
    content = content.replace("はっぴょうかい", "発表会")
    content = content.replace("こまった", "困った")
    content = content.replace("こまらなかった", "困らなかった")
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1742 applied')
