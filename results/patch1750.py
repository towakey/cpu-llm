src = open('memory_server.py').read()
wave = '''    # #1750: leading-は strip corruption family — hh-input-specific class: the は-strip
    # machinery eats the first syllable of は-initial nouns (はなづまり→なづまり junk,
    # write-ack lying). unambiguous words only: はなづまり/はなうた are full-word keys.
    # はこ must be を-collocation keyed — bare はこ is the stem of 運ぶ (はこんだ would
    # corrupt to 箱んだ). はな(鼻/花 ambiguity) and は(歯/topic-marker) deliberately
    # EXCLUDED — documented marginal residual
    content = content.replace("はなづまり", "鼻づまり")
    content = content.replace("はなうた", "鼻歌")
    content = content.replace("はこを", "箱を")
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1750 applied')
