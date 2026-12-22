src = open('memory_server.py').read()
wave = '''    # #1747: わすれた object family — さいふわすれた was keyed but かぎ/しゅくだい/めざまし
    # gaps. kanji parses all natively. keyed object+わすれた, unambiguous reading
    for w_hh, w_kanji in (("かぎ", "鍵"), ("しゅくだい", "宿題"), ("めざまし", "めざまし"),
                          ("けいたい", "携帯"), ("すまほ", "スマホ"), ("べんとう", "弁当")):
        content = content.replace(w_hh + "をわすれた", w_kanji + "を忘れた")
        content = content.replace(w_hh + "わすれた", w_kanji + "を忘れた")
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1747 applied')
