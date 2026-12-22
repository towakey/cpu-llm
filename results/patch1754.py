src = open('memory_server.py').read()
# fix 1: あるばいと must convert before the bare ばいと→バイト at the leisure-wave position
old_baito = '    content = content.replace("ばいと", "バイト")'
new_baito = '''    # #1754: あるばいと longer-first — bare ばいと conversion below would otherwise
    # fire inside あるばいと producing wrong segmentation `あるバイト` (axis 7 class)
    content = content.replace("あるばいと", "アルバイト")
    content = content.replace("ばいと", "バイト")'''
assert old_baito in src
src = src.replace(old_baito, new_baito, 1)
# fix 2: work/school noun unification (position-independent, unambiguous nouns)
wave = '''    # #1754: work/school noun unification — honest-storage hh surfaces unified for
    # cross-script echo consistency. unambiguous readings
    content = content.replace("かいぎ", "会議")
    content = content.replace("めんせつ", "面接")
    content = content.replace("しけん", "試験")
    content = content.replace("じゅぎょう", "授業")
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
# remove the broken first-version wave if present
broken = '''    # #1754: work/school noun unification + あるばいと longer-first fix — partial
    # conversion ばいと→バイト fires inside あるばいと producing wrong segmentation
    # `あるバイト` (axis 7 loop-ordering class). あるばいと→アルバイト must precede.
    # nouns unambiguous; honest-storage hh surfaces unified for cross-script echo
    content = content.replace("あるばいと", "アルバイト")
    content = content.replace("かいぎ", "会議")
    content = content.replace("めんせつ", "面接")
    content = content.replace("しけん", "試験")
    content = content.replace("じゅぎょう", "授業")
'''
if broken in src:
    src = src.replace(broken, '')
open('memory_server.py','w').write(src)
print('patch1754 fixed')
