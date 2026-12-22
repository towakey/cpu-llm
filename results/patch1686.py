src = open('memory_server.py').read()
anchor = '    content = content.replace("初詣いった", "初詣に行った")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1686: daily-destination movement keying — 会社/学校/買い物/スーパー/コンビニ + いった
    # is unambiguously 行った (言った takes person+に, never these bare destination nouns).
    # keyed strings absent from compound verbs and negative forms (verified by enumeration)
    for dest_hh, dest_kanji in (("かいしゃ", "会社"), ("がっこう", "学校"), ("かいもの", "買い物"), ("すーぱー", "スーパー"), ("こんびに", "コンビニ")):
        content = content.replace(dest_hh + "にいった", dest_kanji + "に行った")
        content = content.replace(dest_hh + "へいった", dest_kanji + "に行った")
        content = content.replace(dest_hh + "いった", dest_kanji + "に行った")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1686 applied')
