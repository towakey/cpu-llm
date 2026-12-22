src = open('memory_server.py').read()
anchor = '''    for dest_hh, dest_kanji in (("かいしゃ", "会社"), ("がっこう", "学校"), ("かいもの", "買い物"), ("すーぱー", "スーパー"), ("こんびに", "コンビニ")):'''
assert src.count(anchor) == 1
addition = '''    # #1688: seasonal party destinations — 忘年会/新年会 peak in Dec-Jan, same keyed class
    for party_hh, party_kanji in (("ぼうねんかい", "忘年会"), ("しんねんかい", "新年会")):
        content = content.replace(party_hh + "にいった", party_kanji + "に行った")
        content = content.replace(party_hh + "いった", party_kanji + "に行った")
''' + anchor
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1688 applied')
