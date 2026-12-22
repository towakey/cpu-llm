src = open('memory_server.py').read()
anchor = '    content = content.replace("くすりをかった", "薬を買った")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1700: movement masu-register — same keyed safety class as いった (negative
    # いきませんでした lacks the keyed substring; destination nouns never take 言)
    for dest_m_hh, dest_m_kanji in (("かいしゃ", "会社"), ("がっこう", "学校"), ("すーぱー", "スーパー"), ("こんびに", "コンビニ"), ("びょういん", "病院"), ("かいもの", "買い物")):
        content = content.replace(dest_m_hh + "いきました", dest_m_kanji + "に行きました")
        content = content.replace(dest_m_hh + "にいきました", dest_m_kanji + "に行きました")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1700 applied')
