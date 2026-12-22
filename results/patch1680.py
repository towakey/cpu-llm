# apply AFTER battery428 completes — gift/lending corruption closures
src = open('memory_server.py').read()
anchor = '''    for shop_hh, shop_kanji in (("ふく", "服"), ("かばん", "鞄"), ("しょくざい", "食材"), ("ちけっと", "チケット"), ("みやげ", "お土産"), ("おもちゃ", "おもちゃ")):
        content = content.replace(shop_hh + "をかった", shop_kanji + "を買った")
        content = content.replace(shop_hh + "かった", shop_kanji + "を買った")'''
addition = anchor + '''
    # #1680: gift/lending — `はなもらった` hits the leading-は strip and lands as junk
    # topic な (write-ack lying); `おかねかした` fuses か into the topic. keyed phrases:
    # nose is not receivable so はなもらった is unambiguously 花; かした/かりた keyed
    # by the object noun — no compound collision
    content = content.replace("はなをもらった", "花をもらった")
    content = content.replace("はなもらった", "花をもらった")
    content = content.replace("おかねをかした", "お金を貸した")
    content = content.replace("おかねかした", "お金を貸した")
    content = content.replace("おかねをかりた", "お金を借りた")
    content = content.replace("おかねかりた", "お金を借りた")
    # longer-first: えほんかりた (library picture-book borrowing is real-frequency) must
    # convert before the ほんかりた rule fires inside it and produces え本を借りた junk
    content = content.replace("えほんをかりた", "絵本を借りた")
    content = content.replace("えほんかりた", "絵本を借りた")
    content = content.replace("ほんをかりた", "本を借りた")
    content = content.replace("ほんかりた", "本を借りた")'''
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1680 applied')
