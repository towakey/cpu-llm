import os
src = open('memory_server.py').read()
wave = '''    # #1794: office/music/vegetable/fruit-alcohol waves + latent corruption closures
    content = content.replace("ぷりんとをした", "プリントをした")  # note: ぷりん fires inside upstream — cover below
    content = content.replace("プリンとをした", "プリントをした")  # axis-5 cover — bare ぷりん terminal collision
    content = content.replace("ぷりんとをして", "プリントをして")
    content = content.replace("プリンとをして", "プリントをして")
    content = content.replace("こぴーをとった", "コピーを取った")
    content = content.replace("こぴーをとって", "コピーを取って")
    content = content.replace("しょるいをかいた", "書類を書いた")
    content = content.replace("しょるいをかいて", "書類を書いて")
    content = content.replace("しょるい", "書類")
    content = content.replace("はさみをかった", "はさみを買った")
    content = content.replace("はさみをかって", "はさみを買って")
    content = content.replace("ぷりんたーをかった", "プリンターを買った")
    content = content.replace("プリンたーをかった", "プリンターを買った")  # axis-5 cover — bare ぷりん upstream collision (latent corruption closure)
    content = content.replace("プリンたーをかって", "プリンターを買って")
    content = content.replace("ぷりんたーをかって", "プリンターを買って")
    content = content.replace("でんちゅう", "電柱")  # note: でんち conversion fires inside upstream — cover below
    content = content.replace("電池ゅう", "電柱")  # axis-5 cover — semantic flip closure (電池≠電柱)
    content = content.replace("ばいおりんをひいた", "バイオリンを弾いた")  # 弾/引 homophone — collocate keyed only
    content = content.replace("ばいおりんをひいて", "バイオリンを弾いて")
    content = content.replace("ばいおりん", "バイオリン")
    content = content.replace("ふるーとをふいた", "フルートを吹いた")  # 吹/拭 homophone — collocate keyed only
    content = content.replace("ふるーとをふいて", "フルートを吹いて")
    content = content.replace("ふるーと", "フルート")
    content = content.replace("とまと", "トマト")
    content = content.replace("ぴーまん", "ピーマン")
    content = content.replace("ぶたにく", "豚肉")
    content = content.replace("ぶた肉", "豚肉")  # axis-5 cover
    content = content.replace("とりにく", "鶏肉")
    content = content.replace("とり肉", "鶏肉")  # axis-5 cover
    content = content.replace("ぎゅうにく", "牛肉")
    content = content.replace("ぎゅう肉", "牛肉")  # axis-5 cover
    content = content.replace("じゃがいも", "じゃがいも")
    content = content.replace("すいかをたべた", "スイカを食べた")
    content = content.replace("すイカを食べた", "スイカを食べた")  # axis-5 cover — いかをたべた collocate key collides inside すいかをたべた (patch1792 internal collision)
    content = content.replace("すいかをたべて", "スイカを食べて")
    content = content.replace("すイカを食べて", "スイカを食べて")
    content = content.replace("すいかをかった", "スイカを買った")
    content = content.replace("はいぼーる", "ハイボール")
'''
anchor = '    content = content.replace("えさあげて", "餌をあげて")'
idx = src.index(anchor) + len(anchor) + 1
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1794 applied')
