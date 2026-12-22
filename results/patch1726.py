src = open('memory_server.py').read()
anchor = '''    # #1725: experience-pattern + count-infix hh parity gaps. `なべのけいけんは？` and'''
assert src.count(anchor) == 1
wave = '''    # #1726: wh-query hh parity — どこいった？/なにみた？ false-denied while kanji echoes.
    # wh+いった unambiguously 行った (言った takes person+に). negative forms contain
    # no positive key substrings (みなかった/いかなかった lack みた/いった)
    for wh in ("どこ", "どこか", "いつ", "だれと", "だれかと", "なにしに", "どこへ"):
        content = content.replace(wh + "いった", wh + "行った")
        content = content.replace(wh + "いく", wh + "行く")
        content = content.replace(wh + "いかなかった", wh + "行かなかった")
        content = content.replace(wh + "いって", wh + "行って")
    for v_hh, v_kanji in (("みた", "見た"), ("よんだ", "読んだ"), ("のんだ", "飲んだ"), ("たべた", "食べた"), ("みる", "見る"), ("よむ", "読む"), ("のむ", "飲む"), ("たべる", "食べる")):
        content = content.replace("なに" + v_hh, "何を" + v_kanji)
        content = content.replace("なにを" + v_hh, "何を" + v_kanji)
'''
src = src.replace(anchor, wave + anchor, 1)
open('memory_server.py','w').write(src)
print('patch1726 applied')
