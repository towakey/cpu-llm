src = open('memory_server.py').read()
wave = '''    # #1777: person-noun conversions — せんぱい/こうはい/となりのひと unambiguous bare
    content = content.replace("せんぱい", "先輩")
    content = content.replace("こうはい", "後輩")
    content = content.replace("となりのひと", "隣の人")
'''
marker = '    # #1776: place+で keyed conversions'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1777 applied')
