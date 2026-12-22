src = open('memory_server.py').read()
anchor = '    content = content.replace("もえないごみをだした", "燃えないゴミを出した")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1699: last-mile residuals — はなしきいた leading-は junk instance + なべ/めがね/くすり
    # shopping extension (no compound-final risk — enumerated: long-boot class excluded
    # for くつ, but these three have no compound-forming terminal nouns)
    content = content.replace("はなしをきいた", "話を聞いた")
    content = content.replace("はなしきいた", "話を聞いた")
    content = content.replace("なべたべた", "鍋を食べた")
    content = content.replace("なべをたべた", "鍋を食べた")
    content = content.replace("めがねかった", "眼鏡を買った")
    content = content.replace("めがねをかった", "眼鏡を買った")
    content = content.replace("くすりかった", "薬を買った")
    content = content.replace("くすりをかった", "薬を買った")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1699 applied')
