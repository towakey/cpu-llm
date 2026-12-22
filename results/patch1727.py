src = open('memory_server.py').read()
anchor = '''    # #1726: wh-query hh parity — どこいった？/なにみた？ false-denied while kanji echoes.'''
assert src.count(anchor) == 1
wave = '''    # #1727: copula-form correction hh — `いや、すしだった` deleted the original without
    # substituting (memory-loss corruption): the copula correction machinery infers the
    # verb from discourse but cannot match hh topics. keyed copula conversions close it;
    # longer-first guards for compounds. negative copula safe (じゃなかった has no だった)
    content = content.replace("えほんだった", "絵本だった")
    for meal_hh, meal_kanji in (("あさごはん", "朝ご飯"), ("ひるごはん", "昼ご飯"), ("ばんごはん", "晩ご飯")):
        content = content.replace(meal_hh + "だった", meal_kanji + "だった")
    for obj_hh, obj_kanji in (
        ("すし", "寿司"), ("なべ", "鍋"), ("えいが", "映画"), ("ごはん", "ご飯"),
        ("みず", "水"), ("おちゃ", "お茶"), ("ほん", "本"), ("まんが", "漫画"),
        ("ふく", "服"), ("かばん", "鞄"),
    ):
        content = content.replace(obj_hh + "だった", obj_kanji + "だった")
'''
src = src.replace(anchor, wave + anchor, 1)
open('memory_server.py','w').write(src)
print('patch1727 applied')
