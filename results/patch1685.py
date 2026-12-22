# apply AFTER battery431 completes — hatsumode movement + seasonal orthography sync
src = open('memory_server.py').read()
anchor = '    content = content.replace("おぞうに", "お雑煮")'
addition = anchor + '''
    # #1685: 初詣 movement — the one residual from the seasonal simulation;
    # same keyed class as Xいった (shrine-visit + いった never reads 言った)
    content = content.replace("はつもうでにいった", "初詣に行った")
    content = content.replace("はつもうでいった", "初詣に行った")'''
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
# orthography table sync for seasonal object-frame parity
oanchor = '    "そうじ": "掃除", "りょうり": "料理", "うんどう": "運動", "べんきょう": "勉強",'
oaddition = '    "はつゆめ": "初夢", "おせち": "おせち", "おぞうに": "お雑煮", "おもち": "おもち", "おみくじ": "おみくじ", "おとしだま": "おとしだま", "ねんがじょう": "年賀状", "ふくぶくろ": "福袋",\n' + oanchor
assert src.count(oanchor) == 1
src = src.replace(oanchor, oaddition, 1)
open('memory_server.py','w').write(src)
print('patch1685 applied')
