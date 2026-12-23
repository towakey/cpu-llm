src = open('memory_server.py').read()
wave = '''    # #1787: pet conversions — animal+をかった keyed is unambiguous 飼った (買/勝/飼
    # triple homophone resolved by noun-collocation); animal+がないた is 鳴いた
    for pet_hh, pet_kanji in (("ねこ", "猫"), ("いぬ", "犬"), ("はむすたー", "ハムスター"), ("とり", "鳥"), ("きんぎょ", "金魚"), ("うさぎ", "うさぎ"), ("かめ", "亀")):
        content = content.replace(pet_hh + "をかった", pet_kanji + "を飼った")
        content = content.replace(pet_hh + "がないた", pet_kanji + "が鳴いた")
        content = content.replace(pet_hh + "にえさを", pet_kanji + "に餌を")
    content = content.replace("ねこがにげた", "猫が逃げた")
    content = content.replace("いぬがにげた", "犬が逃げた")
    content = content.replace("にげた", "逃げた")
    content = content.replace("にげて", "逃げて")
    content = content.replace("ぺっとしょっぷにいった", "ペットショップに行った")
    content = content.replace("ペットショップにいった", "ペットショップに行った")
    content = content.replace("ぺっとしょっぷ", "ペットショップ")
    content = content.replace("いぬのさんぽにいった", "犬の散歩に行った")
    content = content.replace("犬の散歩にいった", "犬の散歩に行った")
    content = content.replace("いぬのさんぽ", "犬の散歩")
    content = content.replace("えさをあげた", "餌をあげた")
    content = content.replace("えさをやった", "餌をやった")
'''
marker = '    # #1786: work vocabulary wave'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1787 applied')
