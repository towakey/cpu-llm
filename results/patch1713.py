src = open('memory_server.py').read()
anchor = '    content = content.replace("がちゃをまわした", "ガチャを回した")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1713: household residuals — keyed; おもちついた keyed on おもち disambiguates 着/付/突
    content = content.replace("ふろわいた", "風呂が沸いた")
    content = content.replace("ふろがわいた", "風呂が沸いた")
    content = content.replace("はやねした", "早寝した")
    content = content.replace("おもちついた", "おもちをついた")
    content = content.replace("おもちをついた", "おもちをついた")
    content = content.replace("しめかざりかざった", "しめ飾りを飾った")
    content = content.replace("しめかざりをかざった", "しめ飾りを飾った")
    content = content.replace("ねことあそんだ", "猫と遊んだ")
    content = content.replace("いぬとあそんだ", "犬と遊んだ")
    content = content.replace("おちゃいれた", "お茶を淹れた")
    content = content.replace("おちゃをいれた", "お茶を淹れた")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1713 applied')
