src = open('memory_server.py').read()
wave = '''    # #1773: season+に keyed conversions — particle-keyed to avoid はるか/なつかしい
    # collisions. hh `はるに` was None while kanji 春に parses (parity gap)
    content = content.replace("はるに", "春に")
    content = content.replace("なつに", "夏に")
    content = content.replace("あきに", "秋に")
    content = content.replace("ふゆに", "冬に")
'''
marker = '    # #1772: habitual frequency terms'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1773 applied')
