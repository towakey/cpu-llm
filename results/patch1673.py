# apply AFTER battery425 completes (chain with patch1672) — morning routine hh
src = open('memory_server.py').read()
anchor = '    content = content.replace("あるいていった", "歩いて行った")'
addition = anchor + '''
    # #1673: morning routine — 顔を洗った/歯を磨いた/早起き/目が覚めた daily-frequency.
    # phrase-keyed where the noun keys the reading; あらった single-reading bare-safe
    content = content.replace("かおをあらった", "顔を洗った")
    content = content.replace("かおあらった", "顔を洗った")
    content = content.replace("はをみがいた", "歯を磨いた")
    content = content.replace("はやおき", "早起き")
    content = content.replace("めがさめた", "目が覚めた")'''
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1673 applied')
