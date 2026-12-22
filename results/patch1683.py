# apply AFTER battery430 completes — visitor/return-source/play keyed wave
src = open('memory_server.py').read()
anchor = '    content = content.replace("らいんおくった", "LINEを送った")'
addition = anchor + '''
    # #1683: visitor family — person/animal noun+きた keys the 来た reading (北 never
    # follows a person noun in event-logging position). からかえった source-keyed
    # converges hh inputs onto the kanji movement-frame topic instead of the divergent
    # 帰り stem key. あそんだ single-reading bare-safe (no compound ends in あそんだ)
    for visitor_hh, visitor_kanji in (("ともだち", "友達"), ("かれし", "彼氏"), ("かのじょ", "彼女"), ("せんせい", "先生"), ("ねこ", "猫"), ("いぬ", "犬"), ("かぞく", "家族"), ("あに", "兄"), ("あね", "姉"), ("おとうと", "弟"), ("いもうと", "妹"), ("ちち", "父"), ("はは", "母")):
        content = content.replace(visitor_hh + "がきた", visitor_kanji + "が来た")
        content = content.replace(visitor_hh + "きた", visitor_kanji + "が来た")
    for src_hh, src_kanji in (("がっこう", "学校"), ("かいしゃ", "会社"), ("しごと", "仕事"), ("びょういん", "病院")):
        content = content.replace(src_hh + "からかえった", src_kanji + "から帰った")
    content = content.replace("あそんだ", "遊んだ")
    # companion variants — おとうさん/おかあさん are the dominant casual register;
    # the companion lexicon only knows the kanji forms
    content = content.replace("おとうさん", "お父さん")
    content = content.replace("おかあさん", "お母さん")'''
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1683 applied')
