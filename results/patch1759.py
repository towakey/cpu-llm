src = open('memory_server.py').read()
wave = '''    # #1759: complex-input integration gaps — げーむくりあした produced SEVERE corruption
    # (`明日きのうげーむくりだ` nonsense + wrong-date write-ack lying) when unconverted.
    # kanji parses クリアした natively. しゅくだいおわった keyed BEFORE bare しゅくだい
    # (ordering: bare conversion would destroy the collocation key — axis 5)
    content = content.replace("しゅくだいおわった", "宿題が終わった")
    content = content.replace("しゅくだいがおわった", "宿題が終わった")
    content = content.replace("しゅくだい", "宿題")
    content = content.replace("げーむ", "ゲーム")
    content = content.replace("くりあした", "クリアした")
    content = content.replace("くりあ", "クリア")
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1759 applied')
