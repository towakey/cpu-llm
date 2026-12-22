src = open('memory_server.py').read()
wave = '''    # #1774: watch-noun+みて keyed conversions — te-chain forms (えいがみてきた/みてた)
    # miss the existing みた/みる/みなかった keys leaving the noun hh → parse None while
    # kanji 映画見てきた parses fine. same noun-keyed method as the watch waves
    for wte_hh, wte_kanji in (("えいが", "映画"), ("やきゅう", "野球"), ("しあい", "試合"), ("はなび", "花火"), ("ばすけ", "バスケ"), ("さっかー", "サッカー"), ("らいぶ", "ライブ"), ("こんさーと", "コンサート"), ("すもう", "相撲"), ("てれび", "テレビ"), ("どらま", "ドラマ"), ("あにめ", "アニメ")):
        content = content.replace(wte_hh + "みて", wte_kanji + "見て")
        content = content.replace(wte_hh + "見て", wte_kanji + "見て")  # axis-5 post-conversion cover
    for yte_hh, yte_kanji in (("えほん", "絵本"), ("まんが", "漫画"), ("しんぶん", "新聞"), ("ほん", "本")):
        content = content.replace(yte_hh + "よんで", yte_kanji + "読んで")
        content = content.replace(yte_hh + "読んで", yte_kanji + "読んで")  # axis-5 cover
'''
marker = '    # #1773: season+に keyed conversions'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1774 applied')
