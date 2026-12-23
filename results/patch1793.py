import os
src = open('memory_server.py').read()
wave = '''    # #1793: leisure venue/activity wave
    content = content.replace("ぷーる", "プール")
    content = content.replace("じんじゃ", "神社")
    content = content.replace("おてら", "お寺")
    content = content.replace("しろをみた", "城を見た")  # しろくま(白熊) collision — keyed only
    content = content.replace("しろをみて", "城を見て")
    content = content.replace("しろにいった", "城に行った")
    content = content.replace("すのぼ", "スノボ")
    content = content.replace("さいくりんぐ", "サイクリング")

    for lv_hh, lv_kanji in (("ぷーる", "プール"), ("じんじゃ", "神社"), ("おてら", "お寺"), ("すのぼ", "スノボ"), ("さいくりんぐ", "サイクリング")):
        content = content.replace(lv_hh + "にいった", lv_kanji + "に行った")
        content = content.replace(lv_kanji + "にいった", lv_kanji + "に行った")
        content = content.replace(lv_hh + "にいって", lv_kanji + "に行って")
        content = content.replace(lv_kanji + "にいって", lv_kanji + "に行って")'
    content = content.replace("べびーかー", "ベビーカー")
    content = content.replace("ほにゅうびん", "哺乳瓶")
    content = content.replace("おむつをかえた", "おむつを替えた")  # 替/変/換 homophone — collocate keyed only
    content = content.replace("おむつをかえて", "おむつを替えて")
    content = content.replace("おむつ", "おむつ")
    content = content.replace("にゅうえんした", "入園した")
    content = content.replace("にゅうえんして", "入園して")
    content = content.replace("おやかいにいった", "親会に行った")
    content = content.replace("親会にいった", "親会に行った")
    content = content.replace("おやかいにいって", "親会に行って")

    content = content.replace("さんた", "サンタ")
    content = content.replace("かざった", "飾った")
    content = content.replace("かざって", "飾って")
    content = content.replace("つりー", "ツリー")
    content = content.replace("いるみねーしょん", "イルミネーション")
''
anchor = '    content = content.replace("まけて", "負けて")'
idx = src.index(anchor) + len(anchor) + 1
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1793 applied')
