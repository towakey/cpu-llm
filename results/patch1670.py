# apply AFTER battery424 completes — hh intransitive visitor/sound verbs
src = open('memory_server.py').read()
anchor = '    content = content.replace("そうだん", "相談")'
addition = anchor + '''
    # #1670: intransitive visitor/sound verbs — 友達が来た/赤ちゃんが笑った/犬が吠えた are
    # daily-log staples. きた MUST be が-keyed: bare きた is 北-homophonous and a compound
    # verb suffix (てきた collapse), but がきた only occurs when 来た is the inflected verb
    # (substring collision enumeration verified: かかってきた/できた/つれてきた all safe).
    # わらった/ほえた are single-reading, bare-safe
    content = content.replace("がきた", "が来た")
    content = content.replace("わらった", "笑った")
    content = content.replace("ほえた", "吠えた")'''
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1670 applied')
