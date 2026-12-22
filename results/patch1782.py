src = open('memory_server.py').read()
wave = '''    # #1782: ceremony/social event conversions — けっこんしき must convert before the
    # bare けっこん conversion fires inside it (結婚しき semi-corruption — axis 1/5)
    content = content.replace("けっこんしき", "結婚式")
    content = content.replace("結婚しき", "結婚式")  # axis-5 post-conversion cover
    content = content.replace("おそうしき", "お葬式")
    content = content.replace("どうそうかい", "同窓会")
    content = content.replace("のみかい", "飲み会")
    content = content.replace("かんぱいした", "乾杯した")
    content = content.replace("かんぱいをした", "乾杯をした")
    content = content.replace("かんぱいして", "乾杯して")
    for ev_hh, ev_kanji in (("けっこんしき", "結婚式"), ("おそうしき", "お葬式"), ("どうそうかい", "同窓会"), ("のみかい", "飲み会"), ("ぱーてぃー", "パーティー")):
        content = content.replace(ev_hh + "にいった", ev_kanji + "に行った")
        content = content.replace(ev_kanji + "にいった", ev_kanji + "に行った")
'''
marker = '    # #1781: adjective/state conversions'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1782 applied')
