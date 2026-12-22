src = open('memory_server.py').read()
wave = '''    # #1784: leisure destination+にいった keyed — same noun-keyed method as #1782
    # events. covers the noun conversion itself as a side effect of the keyed target
    for lei_hh, lei_kanji in (("ばーべきゅー", "バーベキュー"), ("はいきんぐ", "ハイキング"), ("かいすいよく", "海水浴"), ("ゆうえんち", "遊園地"), ("どうぶつえん", "動物園"), ("すいぞくかん", "水族館"), ("はくぶつかん", "博物館"), ("びじゅつかん", "美術館"), ("ぼたにかるがーでん", "植物園"), ("こうえん", "公園")):
        content = content.replace(lei_hh + "にいった", lei_kanji + "に行った")
        content = content.replace(lei_kanji + "にいった", lei_kanji + "に行った")
    content = content.replace("ばーべきゅーした", "バーベキューした")
    content = content.replace("ばーべきゅーをした", "バーベキューをした")
    content = content.replace("ばーべきゅーして", "バーベキューして")
'''
marker = '    # #1783: medical noun conversions'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1784 applied')
