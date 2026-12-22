# apply AFTER battery427 completes — Xいった leisure movement phrase-keyed wave
src = open('memory_server.py').read()
anchor = '    content = content.replace("おなかこわした", "お腹を壊した")'
addition = anchor + '''
    # #1678: Xいった leisure movement — bare いった is the documented 行/言 homophone
    # boundary, but place/event-noun+いった is unambiguous: 言った takes person+に,
    # never a bare place/event noun — the noun keying resolves the homophone by
    # construction. high-frequency leisure movement logging family
    for leisure_hh, leisure_kanji in (("おんせん", "温泉"), ("らいぶ", "ライブ"), ("こんさーと", "コンサート"), ("どらいぶ", "ドライブ"), ("きゃんぷ", "キャンプ"), ("つり", "釣り"), ("ぴくにっく", "ピクニック"), ("ぼーりんぐ", "ボーリング"), ("えいがかん", "映画館"), ("しぶや", "渋谷"), ("しんじゅく", "新宿"), ("いけぶくろ", "池袋")):
        content = content.replace(leisure_hh + "にいった", leisure_kanji + "に行った")
        content = content.replace(leisure_hh + "いった", leisure_kanji + "に行った")
        content = content.replace(leisure_hh + "へいった", leisure_kanji + "に行った")'''
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1678 applied')
