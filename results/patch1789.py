src = open('memory_server.py').read()
wave = '''    # #1789: drinks & sweets wave
    content = content.replace("わいん", "ワイン")
    content = content.replace("にほんしゅ", "日本酒")
    content = content.replace("ちょこれーと", "チョコレート")
    content = content.replace("あいすくりーむ", "アイスクリーム")
    content = content.replace("どらやき", "どら焼き")
    content = content.replace("たいやき", "たい焼き")
    content = content.replace("じょぎんぐ", "ジョギング")
    content = content.replace("うぉーきんぐ", "ウォーキング")
    content = content.replace("すいえい", "水泳")
    content = content.replace("おんがくかいにいった", "音楽会に行った")
    content = content.replace("音楽会にいった", "音楽会に行った")
    content = content.replace("おんがくかい", "音楽会")
    content = content.replace("ふぇりー", "フェリー")
    content = content.replace("ものれーる", "モノレール")
    content = content.replace("ろーぷうぇい", "ロープウェイ")
'''
marker = '    # #1787: pet conversions'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1789 applied')
