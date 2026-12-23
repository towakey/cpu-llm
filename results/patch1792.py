src = open('memory_server.py').read()
wave = '''    # #1792: travel detail wave
    for tr_hh, tr_kanji in (("えき", "駅"), ("くるず", "クルーズ"), ("とざん", "登山"), ("みんしゅく", "民宿")):
        content = content.replace(tr_hh + "にいった", tr_kanji + "に行った")
        content = content.replace(tr_kanji + "にいった", tr_kanji + "に行った")
    content = content.replace("みんしゅくにとまった", "民宿に泊まった")
    content = content.replace("民宿にとまった", "民宿に泊まった")
    content = content.replace("みんしゅく", "民宿")
    content = content.replace("きゃんぷじょうにとまった", "キャンプ場に泊まった")
    content = content.replace("キャンプ場にとまった", "キャンプ場に泊まった")
    content = content.replace("おんせんりょこう", "温泉旅行")
    content = content.replace("おんせん旅行", "温泉旅行")  # axis-5 cover
    content = content.replace("ひとりたび", "一人旅")
    content = content.replace("とざん", "登山")
    content = content.replace("えび", "エビ")
    content = content.replace("かに", "カニ")
    content = content.replace("ほたて", "ホタテ")
    content = content.replace("うに", "ウニ")
    content = content.replace("たこをたべた", "タコを食べた")  # タコ/凪 — collocate keyed (たこをあげたは凧)
    content = content.replace("たこをたべて", "タコを食べて")
    content = content.replace("さけをたべた", "鮭を食べた")  # 鮭/酒 homophone — collocate keyed only
    content = content.replace("さけをかって", "鮭を買って")
    content = content.replace("いかをたべた", "イカを食べた")  # イカ/以下 — collocate keyed
    content = content.replace("いかをたべて", "イカを食べて")
    content = content.replace("ちゃーはん", "チャーハン")
    content = content.replace("おむらいす", "オムライス")
    content = content.replace("かれーらいす", "カレーライス")
    content = content.replace("カレーらいす", "カレーライス")  # axis-5 cover
    content = content.replace("はやしらいす", "ハヤシライス")
    content = content.replace("かつどん", "カツ丼")
    content = content.replace("ぎゅうどん", "牛丼")
    content = content.replace("おやこどん", "親子丼")
    content = content.replace("てんどん", "天丼")
    content = content.replace("うなどん", "うな丼")
    content = content.replace("やきそば", "焼きそば")
    content = content.replace("やきうどん", "焼きうどん")
    content = content.replace("しょくぱん", "食パン")
    content = content.replace("くろわっさん", "クロワッサン")
    content = content.replace("めろんぱん", "メロンパン")
    content = content.replace("メロンぱん", "メロンパン")  # axis-5 cover
    content = content.replace("かれーぱん", "カレーパン")
    content = content.replace("カレーぱん", "カレーパン")  # axis-5 cover
    content = content.replace("ころっけ", "コロッケ")
    content = content.replace("てんぷら", "天ぷら")
    content = content.replace("しゅうまい", "シュウマイ")
    content = content.replace("はるまき", "春巻き")
    content = content.replace("まっちゃ", "抹茶")
    content = content.replace("ここあ", "ココア")
    content = content.replace("こうちゃ", "紅茶")
'''
# insert after #1791 wave — anchor on a late conversion
anchor = '    content = content.replace("わっふる", "ワッフル")'
idx = src.index(anchor) + len(anchor) + 1
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1792 applied')
