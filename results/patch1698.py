src = open('memory_server.py').read()
anchor = '    content = content.replace("ねつがさがった", "熱が下がった")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1698: cleaning family — object-keyed homophone resolution (拭/吹, 片付)
    content = content.replace("まどふいた", "窓を拭いた")
    content = content.replace("まどをふいた", "窓を拭いた")
    content = content.replace("ゆかふいた", "床を拭いた")
    content = content.replace("ゆかをふいた", "床を拭いた")
    content = content.replace("へやかたづけた", "部屋を片付けた")
    content = content.replace("へやをかたづけた", "部屋を片付けた")
    content = content.replace("かたづけた", "片付けた")
    content = content.replace("へやそうじした", "部屋を掃除した")
    content = content.replace("といれそうじした", "トイレを掃除した")
    content = content.replace("もえないごみだした", "燃えないゴミを出した")
    content = content.replace("もえないごみをだした", "燃えないゴミを出した")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1698 applied')
