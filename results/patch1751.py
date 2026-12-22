src = open('memory_server.py').read()
wave = '''    # #1751: time-of-day+は keyed — kanji parses 昼は/夜は/朝は topic-time constructions
    # natively (ひるはかれーたべた hh None vs kanji parse). particle-anchored keys only:
    # bare conversion impossible — あさって (day-after-tomorrow) and によって collisions.
    # covers the lunch/dinner-report register which is high-frequency casual input
    content = content.replace("ひるは", "昼は")
    content = content.replace("よるは", "夜は")
    content = content.replace("あさは", "朝は")
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1751 applied')
