src = open('memory_server.py').read()
anchor = '''    # #1718: negative verb-form hh — same keyed discipline. opens hh negative verification
    # (`なべたべなかった？` echoes negative memory)
    for obj_hh, obj_kanji, neg_hh, neg_kanji in ('''
assert src.count(anchor) == 1
guard = '''    # #1719: longer-first compound protection — the keyed negative loop's object substrings
    # collide inside compounds, orphaning prefix fragments. 絵本 before ほん,
    # あさ/ひる/ばんごはん (high-frequency meal words) before ごはん
    content = content.replace("えほんよまなかった", "絵本を読まなかった")
    content = content.replace("えほんをよまなかった", "絵本を読まなかった")
    content = content.replace("えほんよまない", "絵本を読まない")
    content = content.replace("えほんをよまない", "絵本を読まない")
    for meal_hh, meal_kanji in (("あさごはん", "朝ご飯"), ("ひるごはん", "昼ご飯"), ("ばんごはん", "晩ご飯")):
        content = content.replace(meal_hh + "たべなかった", meal_kanji + "を食べなかった")
        content = content.replace(meal_hh + "をたべなかった", meal_kanji + "を食べなかった")
        content = content.replace(meal_hh + "たべない", meal_kanji + "を食べない")
        content = content.replace(meal_hh + "をたべない", meal_kanji + "を食べない")
'''
src = src.replace(anchor, guard + anchor, 1)
open('memory_server.py','w').write(src)
print('patch1719 applied')
