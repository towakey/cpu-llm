src = open('memory_server.py').read()
anchor = '    "てれび": "テレビ", "らじお": "ラジオ", "ぎたー": "ギター", "ぴあの": "ピアノ", "べんきょう": "勉強", "そうじ": "掃除", "せんたく": "洗濯", "うんどう": "運動", "さんぽ": "散歩", "にほん": "日本",'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1704: query-verification parity sync — the write-side keyed conversions opened these
    # domains, but hh queries canonicalize ONLY through this table, leaving verification
    # patchwork (くすり○/ふく× same class). truthfulness verified: absent memories and wrong
    # dates still honestly deny — the table only canonicalizes unambiguous topic readings
    "ふく": "服", "かばん": "鞄", "しゃしん": "写真", "めーる": "メール", "ぱそこん": "パソコン", "すまほ": "スマホ", "あたま": "頭", "じっか": "実家", "うち": "うち", "とうきょう": "東京", "おおさか": "大阪", "きょうと": "京都", "ほてる": "ホテル", "りょかん": "旅館", "くうこう": "空港", "なべ": "鍋", "めがね": "眼鏡", "はな": "花", "おまつり": "お祭り", "まつり": "祭り", "はなび": "花火",'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1704 applied')
