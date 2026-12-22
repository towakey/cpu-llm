src = open('memory_server.py').read()
loop_anchor = '    for leisure_hh, leisure_kanji in (("おんせん", "温泉"),'
assert src.count(loop_anchor) == 1
block = '''    # #1693: longer-first collision protections — keyed conversions can substring-collide
    # inside longer nouns (まつり ends in つり; たたいた contains たいた). these must fire
    # BEFORE the colliding conversion loops below or the short key hits first
    content = content.replace("おまつりいった", "お祭りに行った")
    content = content.replace("おまつりにいった", "お祭りに行った")
    content = content.replace("まつりいった", "祭りに行った")
    content = content.replace("まつりにいった", "祭りに行った")
    content = content.replace("どらむたたいた", "ドラムを叩いた")
    content = content.replace("どらむをたたいた", "ドラムを叩いた")
    content = content.replace("はなびみた", "花火を見た")
    content = content.replace("はなびをみた", "花火を見た")
    content = content.replace("はなみいった", "花見に行った")
    content = content.replace("はなみにいった", "花見に行った")
'''
src = src.replace(loop_anchor, block + loop_anchor, 1)
open('memory_server.py','w').write(src)
print('patch1693 applied')
