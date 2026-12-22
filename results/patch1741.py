src = open('memory_server.py').read()
wave = '''    # #1741: health frame coverage — Xがでた symptom frame and 具合/歯を抜いた.
    # kanji parses these natively; hh gaps. くしゃみ/じんましん are conventionally kana
    # even in kanji text so only the verb/frame converts
    content = content.replace("くしゃみがでた", "くしゃみが出た")
    content = content.replace("じんましんがでた", "じんましんが出た")
    content = content.replace("ぐあいがわるかった", "具合が悪かった")
    content = content.replace("ぐあいがわるい", "具合が悪い")
    content = content.replace("はをぬいた", "歯を抜いた")
    content = content.replace("はがぬけた", "歯が抜けた")
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1741 applied')
