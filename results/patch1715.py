src = open('memory_server.py').read()
anchor = '    content = content.replace("おちゃをいれた", "お茶を淹れた")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1715: transport/money residuals — keyed; all keys unique no negative/compound collisions.
    # 駐車場停めた deliberately omitted: kanji frame itself is incapable (uniform honest-None) —
    # converting into an incapable frame turns honest-None into junk-write (#1692 lesson)
    content = content.replace("ぎんこういった", "銀行に行った")
    content = content.replace("ぎんこうにいった", "銀行に行った")
    content = content.replace("さいふわすれた", "財布を忘れた")
    content = content.replace("さいふをわすれた", "財布を忘れた")
    content = content.replace("きっぷかった", "切符を買った")
    content = content.replace("きっぷをかった", "切符を買った")
    content = content.replace("がそりんいれた", "ガソリンを入れた")
    content = content.replace("がそりんをいれた", "ガソリンを入れた")
    content = content.replace("こうそくつかった", "高速を使った")
    content = content.replace("こうそくをつかった", "高速を使った")
    content = content.replace("ぽいんとつかった", "ポイントを使った")
    content = content.replace("ぽいんとをつかった", "ポイントを使った")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1715 applied')
