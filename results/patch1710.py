src = open('memory_server.py').read()
anchor = '    content = content.replace("かいものにいくよてい", "買い物に行く予定")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1710: service/leisure destination wave — same keyed pattern as #1686 family;
    # かふぇ/いざかや/はいしゃ/びよういん/もーるいった collide with no negative/compound (enumerated)
    for dest2_hh, dest2_kanji in (("かふぇ", "カフェ"), ("いざかや", "居酒屋"), ("はいしゃ", "歯医者"), ("びよういん", "美容院"), ("しょっぴんぐもーる", "ショッピングモール")):
        content = content.replace(dest2_hh + "いった", dest2_kanji + "に行った")
        content = content.replace(dest2_hh + "にいった", dest2_kanji + "に行った")
        content = content.replace(dest2_hh + "へいった", dest2_kanji + "に行った")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1710 applied')
