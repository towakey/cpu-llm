# apply AFTER battery428 completes — shopping noun-keyed first wave
src = open('memory_server.py').read()
anchor = '''    for leisure_hh, leisure_kanji in (("おんせん", "温泉"), ("らいぶ", "ライブ"), ("こんさーと", "コンサート"), ("どらいぶ", "ドライブ"), ("きゃんぷ", "キャンプ"), ("つり", "釣り"), ("ぴくにっく", "ピクニック"), ("ぼーりんぐ", "ボーリング"), ("えいがかん", "映画館"), ("しぶや", "渋谷"), ("しんじゅく", "新宿"), ("いけぶくろ", "池袋")):
        content = content.replace(leisure_hh + "にいった", leisure_kanji + "に行った")
        content = content.replace(leisure_hh + "いった", leisure_kanji + "に行った")
        content = content.replace(leisure_hh + "へいった", leisure_kanji + "に行った")'''
addition = anchor + '''
    # #1679: shopping noun-keyed first wave — bare かった is structurally impossible
    # (compound-suffix class, #1647 negative result), but object-noun+かった keys the
    # 買った reading: no compound verb is noun+かった-shaped, and なかった negative
    # forms do not contain the keyed substring. EXCLUDED: おかしかった — genuine
    # adjective homophone (可笑しかった); 本かった marginal-frequency but safe
    for shop_hh, shop_kanji in (("ふく", "服"), ("かばん", "鞄"), ("しょくざい", "食材"), ("ちけっと", "チケット"), ("みやげ", "お土産"), ("おもちゃ", "おもちゃ")):
        content = content.replace(shop_hh + "をかった", shop_kanji + "を買った")
        content = content.replace(shop_hh + "かった", shop_kanji + "を買った")'''
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1679 applied')
