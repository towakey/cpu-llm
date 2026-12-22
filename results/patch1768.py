src = open('memory_server.py').read()
wave = '''    # #1768: seasonal december — くりすますつりー unambiguous compound (the つり→釣り
    # conversion correctly does not fire inside つりー, but the whole compound needs
    # its own key). おおみそかのよていたてた/しんねんかいのよてい are uniform or
    # marginal plan constructions — not scope
    content = content.replace("くりすますつりーをだした", "クリスマスツリーを出した")
    content = content.replace("くりすますつりーだした", "クリスマスツリーを出した")
    content = content.replace("クリスマスツリーだした", "クリスマスツリーを出した")  # post-conversion form — くりすます fires first
    content = content.replace("くりすますつりー", "クリスマスツリー")
    content = content.replace("いるみねーしょん", "イルミネーション")
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1768 applied')
