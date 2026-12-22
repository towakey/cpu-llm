src = open('memory_server.py').read()
old = '''    for leisure_hh, leisure_kanji in (("おんせん", "温泉"), ("こんさーと", "コンサート"), ("どらいぶ", "ドライブ"), ("ぼーりんぐ", "ボーリング"), ("えいがかん", "映画館"), ("しんじゅく", "新宿"), ("いけぶくろ", "池袋"), ("ぴくにっく", "ピクニック"), ("ぱちんこ", "パチンコ"), ("きゃんぷ", "キャンプ"), ("ばいと", "バイト"), ("しぶや", "渋谷"), ("らいぶ", "ライブ"), ("つり", "釣り")):'''
new = '''    # #1758: errand destinations — 郵便局/市役所/本屋/薬屋/電気屋. kanji parses all
    # natively; full-word unambiguous keys, no suffix relations with existing entries
    for leisure_hh, leisure_kanji in (("ゆうびんきょく", "郵便局"), ("しやくしょ", "市役所"), ("ほんや", "本屋"), ("くすりや", "薬屋"), ("でんきや", "電気屋"), ("おんせん", "温泉"), ("こんさーと", "コンサート"), ("どらいぶ", "ドライブ"), ("ぼーりんぐ", "ボーリング"), ("えいがかん", "映画館"), ("しんじゅく", "新宿"), ("いけぶくろ", "池袋"), ("ぴくにっく", "ピクニック"), ("ぱちんこ", "パチンコ"), ("きゃんぷ", "キャンプ"), ("ばいと", "バイト"), ("しぶや", "渋谷"), ("らいぶ", "ライブ"), ("つり", "釣り")):'''
assert old in src
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('patch1758 applied')
