src = open('memory_server.py').read()
anchor = '    content = content.replace("こないだ", "この間")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1702: travel destinations + lodging — year-end travel season peak. cities never
    # take 言; とまった object-keyed 泊 (止まった never takes hotel/ryokan objects)
    for city_hh, city_kanji in (("とうきょう", "東京"), ("おおさか", "大阪"), ("きょうと", "京都"), ("ほっかいどう", "北海道"), ("おきなわ", "沖縄"), ("ふくおか", "福岡"), ("なごや", "名古屋"), ("せんだい", "仙台"), ("ひろしま", "広島"), ("さっぽろ", "札幌"), ("よこはま", "横浜"), ("こうべ", "神戸")):
        content = content.replace(city_hh + "にいった", city_kanji + "に行った")
        content = content.replace(city_hh + "へいった", city_kanji + "に行った")
        content = content.replace(city_hh + "いった", city_kanji + "に行った")
    content = content.replace("りょこういった", "旅行に行った")
    content = content.replace("りょこうにいった", "旅行に行った")
    content = content.replace("ほてるとまった", "ホテルに泊まった")
    content = content.replace("ほてるにとまった", "ホテルに泊まった")
    content = content.replace("りょかんとまった", "旅館に泊まった")
    content = content.replace("りょかんにとまった", "旅館に泊まった")
    content = content.replace("くうこういった", "空港に行った")
    content = content.replace("くうこうにいった", "空港に行った")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1702 applied')
