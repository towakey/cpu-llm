src = open('memory_server.py').read()
wave = '''    # #1753: relationship event hh parity — kanji parses 別れた/生まれた natively.
    # わかれた/うまれた unambiguous verb readings; あかちゃん/けんか/けっこん noun
    # unification for cross-script echo consistency. no compound-embedding collisions
    content = content.replace("わかれた", "別れた")
    content = content.replace("わかれる", "別れる")
    content = content.replace("うまれた", "生まれた")
    content = content.replace("うまれる", "生まれる")
    content = content.replace("あかちゃん", "赤ちゃん")
    content = content.replace("けんか", "喧嘩")
    content = content.replace("けっこん", "結婚")
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1753 applied')
