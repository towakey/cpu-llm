src = open('memory_server.py').read()
wave = '''    # #1772: habitual frequency terms — reverse parity fix. hh `まいにち` was accepted
    # with fused surface while kanji 毎日 is design-rejected (habitual can't pin a date)
    # — hh bypassed the rejection because the form was never recognized as a time word.
    # conversion restores parity in the truthful (rejection) direction
    content = content.replace("まいにち", "毎日")
    content = content.replace("まいしゅう", "毎週")
    content = content.replace("まいつき", "毎月")
    content = content.replace("まいとし", "毎年")
'''
marker = '    # #1771: weekday hh conversions'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1772 applied')
