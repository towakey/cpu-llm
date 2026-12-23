src = open('memory_server.py').read()
wave = '''
    # #1800: grand mass acceptance residuals — movement keyed conversions
    content = content.replace("さんぽいった", "散歩に行った")
    content = content.replace("さんぽにいった", "散歩に行った")
    content = content.replace("さんぽにいって", "散歩に行って")
    content = content.replace("じむいった", "ジムに行った")
    content = content.replace("じむにいった", "ジムに行った")
    content = content.replace("じむにいって", "ジムに行って")
    content = content.replace("ジムにいった", "ジムに行った")
    content = content.replace("かぞくであつまった", "家族が集まった")
    content = content.replace("家族であつまった", "家族が集まった")
    content = content.replace("家族で集まった", "家族が集まった")
    content = content.replace("かぞくであつまって", "家族が集まって")
    content = content.replace("ともだちであつまった", "友達が集まった")
    content = content.replace("友達で集まった", "友達が集まった")
    content = content.replace("みんなであつまった", "みんなが集まった")
    content = content.replace("みんなで集まった", "みんなが集まった")
    content = content.replace("ぐみをたべた", "グミを食べた")
    content = content.replace("ぐみをたべて", "グミを食べて")
    content = content.replace("あめをなめた", "飴をなめた")
    content = content.replace("あめをなめて", "飴をなめて")
    content = content.replace("あめをたべた", "飴を食べた")
    content = content.replace("くちびるがかわいた", "唇が乾いた")
    content = content.replace("くちびるがかわいて", "唇が乾いて")
    content = content.replace("いぬの散歩に行った", "犬の散歩に行った")
    content = content.replace("いぬの散歩に行って", "犬の散歩に行って")
'''
anchor = '    content = content.replace("つかれませんでした", "疲れなかった")'
idx = src.index(anchor) + len(anchor) + 1
src = src[:idx] + '\n' + wave.strip('\n') + '\n' + src[idx:]
open('memory_server.py','w').write(src)
print('patch1800 applied')
