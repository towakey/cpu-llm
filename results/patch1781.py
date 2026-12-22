src = open('memory_server.py').read()
wave = '''    # #1781: adjective/state conversions — いそがしい/ひま unambiguous; つかれてる/てた
    # keyed progressive forms (stem-bare conversion is substring-risky)
    content = content.replace("いそがしかった", "忙しかった")
    content = content.replace("いそがしい", "忙しい")
    content = content.replace("いそがしく", "忙しく")
    content = content.replace("ひまだった", "暇だった")
    content = content.replace("ひまだ", "暇だ")
    content = content.replace("ひまな", "暇な")
    content = content.replace("つかれてる", "疲れてる")
    content = content.replace("つかれてた", "疲れてた")
    content = content.replace("おなかすいた", "お腹すいた")
    content = content.replace("おなかがすいた", "お腹がすいた")
    content = content.replace("のどかわいた", "喉渇いた")
    content = content.replace("のどがかわいた", "喉が渇いた")
'''
marker = '    # #1780: verb orthography wave'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1781 applied')
