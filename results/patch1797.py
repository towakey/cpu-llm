import os
src = open('memory_server.py').read()
wave = '''
    # #1797: conversion-asymmetry + ordering-collision corruption fixes
    content = content.replace("わくちんをうった", "ワクチンを打った")
    content = content.replace("わくちんをうって", "ワクチンを打って")
    content = content.replace("ワクチンをうった", "ワクチンを打った")
    content = content.replace("ワクチンをうって", "ワクチンを打って")
    content = content.replace("電話にでた", "電話に出た")
    content = content.replace("電話にでて", "電話に出て")
    content = content.replace("つゆが開けた", "梅雨が明けた")
    content = content.replace("つゆがあけた", "梅雨が明けた")
    content = content.replace("座布団をしいた", "座布団を敷いた")
    content = content.replace("座布団をしいて", "座布団を敷いて")
    content = content.replace("座布団しいた", "座布団を敷いた")
'''
anchor = '    content = content.replace("かじがあって", "火事があって")'
idx = src.index(anchor) + len(anchor) + 1
src = src[:idx] + '\n' + wave.strip('\n') + '\n' + src[idx:]
# line-modifications
old1 = '("ごみ", "ゴミ"), ("まど", "窓"), ("せんたくもの", "洗濯物"), ("ざぶとん", "布団"), ("でんき", "電気")'
new1 = '("ごみ", "ゴミ"), ("まど", "窓"), ("せんたくもの", "洗濯物"), ("ざぶとん", "座布団"), ("でんき", "電気")'
assert old1 in src
src = src.replace(old1, new1, 1)
old2 = '    content = content.replace("やけど", "やけど")'
new2 = '    content = content.replace("やけど", "火傷")'
assert old2 in src
src = src.replace(old2, new2, 1)
open('memory_server.py','w').write(src)
print('patch1797 applied')
