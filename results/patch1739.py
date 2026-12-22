src = open('memory_server.py').read()
# longer-first reorder inside the leisure loop — らいぶいった ate inside どらいぶいった
# (terminal-match collision: どらいぶ ends in らいぶ). same-loop iteration order is the
# conversion order, so longer/compound keys must precede their suffixes. add ばいと/ぱちんこ
old = '''    for leisure_hh, leisure_kanji in (("おんせん", "温泉"), ("らいぶ", "ライブ"), ("こんさーと", "コンサート"), ("どらいぶ", "ドライブ"), ("きゃんぷ", "キャンプ"), ("つり", "釣り"), ("ぴくにっく", "ピクニック"), ("ぼーりんぐ", "ボーリング"), ("えいがかん", "映画館"), ("しぶや", "渋谷"), ("しんじゅく", "新宿"), ("いけぶくろ", "池袋")):'''
new = '''    for leisure_hh, leisure_kanji in (("おんせん", "温泉"), ("こんさーと", "コンサート"), ("どらいぶ", "ドライブ"), ("ぼーりんぐ", "ボーリング"), ("えいがかん", "映画館"), ("しんじゅく", "新宿"), ("いけぶくろ", "池袋"), ("ぴくにっく", "ピクニック"), ("ぱちんこ", "パチンコ"), ("きゃんぷ", "キャンプ"), ("ばいと", "バイト"), ("しぶや", "渋谷"), ("らいぶ", "ライブ"), ("つり", "釣り")):'''
assert old in src
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('patch1739 applied')
