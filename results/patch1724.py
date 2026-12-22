src = open('memory_server.py').read()
anchor = '''    # #1723: longer-first compound protection for the bare-verb wave — same collisions as #1719'''
assert src.count(anchor) == 1
wave = '''    # #1724: past-form keyed conversions — correction substitution machinery matches
    # canonical frames; without these the hh correction stays hh and the original memory
    # coexists instead of being substituted (kanji correct, hh lying-adjacent parity gap).
    # negative forms safe (みなかった/よまなかった contain no みた/よんだ substring);
    # えほん/meal compounds protected longer-first upstream (#1720)
    for obj_hh, obj_kanji, past_hh, past_kanji in (
        ("えいが", "映画", "みた", "見た"),
        ("ごはん", "ご飯", "たべた", "食べた"), ("すし", "寿司", "たべた", "食べた"),
        ("みず", "水", "のんだ", "飲んだ"), ("おちゃ", "お茶", "のんだ", "飲んだ"),
        ("ほん", "本", "よんだ", "読んだ"), ("まんが", "漫画", "よんだ", "読んだ"),
    ):
        content = content.replace(obj_hh + past_hh, obj_kanji + "を" + past_kanji)
        content = content.replace(obj_hh + "を" + past_hh, obj_kanji + "を" + past_kanji)
'''
src = src.replace(anchor, wave + anchor, 1)
open('memory_server.py','w').write(src)
print('patch1724 applied')
