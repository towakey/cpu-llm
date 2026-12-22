src = open('memory_server.py').read()
anchor = '''        content = content.replace(obj_hh + neg_hh, obj_kanji + "を" + neg_kanji)
        content = content.replace(obj_hh + "を" + neg_hh, obj_kanji + "を" + neg_kanji)'''
assert src.count(anchor) == 1
addition = anchor + '''
    # #1723: longer-first compound protection for the bare-verb wave — same collisions as #1719
    content = content.replace("えほんよむ", "絵本を読む")
    content = content.replace("えほんをよむ", "絵本を読む")
    for meal_hh, meal_kanji in (("あさごはん", "朝ご飯"), ("ひるごはん", "昼ご飯"), ("ばんごはん", "晩ご飯")):
        content = content.replace(meal_hh + "たべる", meal_kanji + "を食べる")
        content = content.replace(meal_hh + "をたべる", meal_kanji + "を食べる")
    # bare-verb object queries — closes the えいがみる？ parity gap, the documented deep
    # residual. negative forms safe (みない/たべない/よまない/のまない contain no positive
    # key substring). ordering: inserted after the plan wave so みるよてい consumes first
    for obj_hh, obj_kanji, v_hh, v_kanji in (
        ("えいが", "映画", "みる", "見る"),
        ("なべ", "鍋", "たべる", "食べる"), ("ごはん", "ご飯", "たべる", "食べる"),
        ("すし", "寿司", "たべる", "食べる"),
        ("みず", "水", "のむ", "飲む"), ("おちゃ", "お茶", "のむ", "飲む"),
        ("ほん", "本", "よむ", "読む"), ("まんが", "漫画", "よむ", "読む"),
    ):
        content = content.replace(obj_hh + v_hh, obj_kanji + "を" + v_kanji)
        content = content.replace(obj_hh + "を" + v_hh, obj_kanji + "を" + v_kanji)'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1723 applied')
