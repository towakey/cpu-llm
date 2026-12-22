src = open('memory_server.py').read()
anchor = '    content = content.replace("はしわたった", "橋を渡った")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1707: body-part pain parity — kanji parses all parts both tenses, hh only the
    # #1645-wave subset. same zero-collision keyed class (part+がいたい unique to pain)
    for part_hh, part_kanji in (("こし", "腰"), ("かた", "肩"), ("ひざ", "膝"), ("あし", "足"), ("て", "手"), ("ゆび", "指"), ("め", "目"), ("みみ", "耳"), ("のど", "喉")):
        content = content.replace(part_hh + "がいたかった", part_kanji + "が痛かった")
        content = content.replace(part_hh + "がいたい", part_kanji + "が痛い")
        content = content.replace(part_hh + "いたかった", part_kanji + "が痛かった")
        content = content.replace(part_hh + "いたい", part_kanji + "が痛い")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1707 applied')
