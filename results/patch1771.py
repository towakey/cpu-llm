src = open('memory_server.py').read()
wave = '''    # #1771: weekday hh conversions — compound forms (`らいしゅうのきんように`)
    # corrupt surface ordering in pure hh (`来週映画をのきんように` junk). bare weekdays
    # except かよう have no non-weekday readings; かよう collides with 通う (Xにかよう)
    # so keyed forms only. longer-first: び-form must precede bare to avoid 月曜び junk
    for wd_hh, wd_kanji in (("げつよう", "月曜"), ("すいよう", "水曜"), ("もくよう", "木曜"), ("きんよう", "金曜"), ("にちよう", "日曜"), ("どよう", "土曜")):
        content = content.replace(wd_hh + "び", wd_kanji + "日")
        content = content.replace(wd_hh, wd_kanji)
    content = content.replace("かようび", "火曜日")
    content = content.replace("かように", "火曜に")
    content = content.replace("かようの", "火曜の")
    # week/month/year time terms — compound patterns require kanji week prefix
    for wm_hh, wm_kanji in (("せんしゅうまつ", "先週末"), ("こんしゅうまつ", "今週末"), ("らいしゅうまつ", "来週末"), ("せんげつまつ", "先月末"), ("こんげつまつ", "今月末"), ("らいげつまつ", "来月末"), ("きょねんまつ", "去年末"), ("らいねんまつ", "来年末")):
        content = content.replace(wm_hh, wm_kanji)
    for wt_hh, wt_kanji in (("せんせんしゅう", "先々週"), ("せんしゅう", "先週"), ("こんしゅう", "今週"), ("らいしゅう", "来週"), ("さらいしゅう", "再来週"), ("せんせんげつ", "先々月"), ("せんげつ", "先月"), ("こんげつ", "今月"), ("らいげつ", "来月"), ("さらいげつ", "再来月"), ("きょねん", "去年"), ("ことし", "今年"), ("らいねん", "来年")):
        content = content.replace(wt_hh, wt_kanji)
    # はんにちまえ/はんとしまえ — kanji 半日前/半年前 parse fine (parity gap)
    content = content.replace("はんにちまえ", "半日前")
    content = content.replace("はんとしまえ", "半年前")
'''
marker = '    # #1770: digit+unit+まえ family'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1771 applied')
