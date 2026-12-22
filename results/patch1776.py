src = open('memory_server.py').read()
# part 1: extension after the #1665 place loop (で/に/へ keyed conversions exist there)
anchor = '''        content = content.replace(place_hh + "へ", place_kanji + "へ")
'''
ext = '''        content = content.replace(place_hh + "へ", place_kanji + "へ")
    # #1776-ext: shop+でかった keyed — bare かった conversion prohibited (買/勝/飼
    # homophone) but shop-collocation is unambiguous 買った (noun-keyed method).
    # axis-5 cover: the place+で loop fires first converting すーぱーで→スーパーで
    # and destroying the hh key — key the post-conversion form too
    for shop_hh, shop_kanji in (("すーぱー", "スーパー"), ("こんびに", "コンビニ"), ("でぱーと", "デパート"), ("ほんや", "本屋"), ("くすりや", "薬屋"), ("でんきや", "電気屋")):
        content = content.replace(shop_hh + "でかった", shop_kanji + "で買った")
        content = content.replace(shop_hh + "でかって", shop_kanji + "で買って")
        content = content.replace(shop_kanji + "でかった", shop_kanji + "で買った")
        content = content.replace(shop_kanji + "でかって", shop_kanji + "で買って")
    # しごと suru-forms — missing from write-side keyed waves
    content = content.replace("しごとした", "仕事した")
    content = content.replace("しごとをした", "仕事をした")
    content = content.replace("しごとして", "仕事して")
    # えいがかんでみた keyed — みた bare conversion absent (noun-keyed)
    content = content.replace("えいがかんでみた", "映画館で見た")
    content = content.replace("えいがかんで見た", "映画館で見た")
'''
assert anchor in src, 'anchor #1665 loop end missing'
src = src.replace(anchor, ext, 1)
# part 2: place+で wave at the #1774 marker
wave = '''    # #1776: place+で keyed conversions — location-collocation hh forms miss noun
    # conversion leaving hh surface or reordering junk (かいしゃで鍋を食べた ordering).
    # で-anchor avoids bare-noun collision classes (うみ/やま stems etc.)
    for place2_hh, place2_kanji in (("うち", "家"), ("かいしゃ", "会社"), ("うみ", "海"), ("やま", "山"), ("れすとらん", "レストラン"), ("でぱーと", "デパート"), ("えいがかん", "映画館"), ("ぷーる", "プール"), ("じむ", "ジム"), ("かいがん", "海岸"), ("きゃんぷじょう", "キャンプ場"), ("しやくしょ", "市役所"), ("くすりや", "薬屋"), ("でんきや", "電気屋")):
        content = content.replace(place2_hh + "で", place2_kanji + "で")
'''
marker = '    # #1774: watch-noun+みて keyed conversions'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1776 applied')
