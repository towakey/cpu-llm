# apply AFTER battery430 completes — new-year seasonal keyed wave
src = open('memory_server.py').read()
anchor = '    content = content.replace("おかあさん", "お母さん")'
if anchor not in src:
    anchor = '    content = content.replace("あそんだ", "遊んだ")'
addition = anchor + '''
    # #1684: new-year seasonal — `はつゆめみた` hits the leading-は strip and lands as
    # junk topic つゆめ (write-ack lying, severe — and 初夢 season is days away).
    # ねんがじょうかいた: 年賀状 keys 書いた over 描いた. ふくぶくろかった extends
    # the shopping keyed class; はつうりいった the movement keyed class;
    # おおそうじおわった the work-end keyed class
    content = content.replace("はつゆめをみた", "初夢を見た")
    content = content.replace("はつゆめみた", "初夢を見た")
    content = content.replace("はつひのでをみた", "初日の出を見た")
    content = content.replace("はつひのでみた", "初日の出を見た")
    content = content.replace("ねんがじょうをかいた", "年賀状を書いた")
    content = content.replace("ねんがじょうかいた", "年賀状を書いた")
    content = content.replace("ねんがじょうをだした", "年賀状を出した")
    content = content.replace("ねんがじょうだした", "年賀状を出した")
    content = content.replace("ふくぶくろをかった", "福袋を買った")
    content = content.replace("ふくぶくろかった", "福袋を買った")
    content = content.replace("はつうりにいった", "初売りに行った")
    content = content.replace("はつうりいった", "初売りに行った")
    content = content.replace("おおそうじがおわった", "大掃除が終わった")
    content = content.replace("おおそうじおわった", "大掃除が終わった")
    content = content.replace("おぞうに", "お雑煮")'''
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1684 applied')
