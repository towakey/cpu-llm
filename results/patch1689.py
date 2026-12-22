src = open('memory_server.py').read()
anchor = '    content = content.replace("初詣いった", "初詣に行った")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1689: potential-negative + desire-destination residuals — zero-collision keyed
    content = content.replace("おきられなかった", "起きられなかった")
    content = content.replace("にほんいきたい", "日本に行きたい")
    content = content.replace("にほんにいきたい", "日本に行きたい")'''
src = src.replace(anchor, addition, 1)
# orthography table additions for common nouns observed in scan
tanchor = '    "はつゆめ": "初夢", "おせち": "おせち", "おぞうに": "お雑煮", "おもち": "おもち", "おみくじ": "おみくじ", "おとしだま": "おとしだま", "ねんがじょう": "年賀状", "ふくぶくろ": "福袋",'
assert src.count(tanchor) == 1
src = src.replace(tanchor, tanchor + '\n    "てれび": "テレビ", "らじお": "ラジオ", "ぎたー": "ギター", "ぴあの": "ピアノ", "べんきょう": "勉強", "そうじ": "掃除", "せんたく": "洗濯", "うんどう": "運動", "さんぽ": "散歩", "にほん": "日本",', 1)
open('memory_server.py','w').write(src)
print('patch1689 applied')
