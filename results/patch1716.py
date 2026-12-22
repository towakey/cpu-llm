src = open('memory_server.py').read()
anchor = '    content = content.replace("ぽいんとをつかった", "ポイントを使った")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1716: kega junk closure — the suru frame splits が as a case particle producing the
    # 1-char topic け (write-ack lying). keyed conversion to the kanji parse path. unique keys.
    # longer-first: あしに/てに variants before generic けがした (same intra-batch lesson as #1698).
    # ストレス溜まった deliberately omitted — kanji frame itself incapable (#1692 lesson)
    content = content.replace("あしにけがした", "足に怪我した")
    content = content.replace("てにけがした", "手に怪我した")
    content = content.replace("けがした", "怪我した")
    content = content.replace("かぜなおった", "風邪が治った")
    content = content.replace("かぜがなおった", "風邪が治った")
    content = content.replace("おこられた", "怒られた")
    content = content.replace("あせった", "焦った")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1716 applied')
