src = open('memory_server.py').read()
anchor = """    # #1723: longer-first compound protection for the bare-verb wave — same collisions as #1719"""
assert src.count(anchor) == 1
wave = """    # #1725: experience-pattern + count-infix hh parity gaps. `なべのけいけんは？` and
    # `なべなんかいたべた？` false-denied while kanji echoes. keyed on the experience
    # suffix / count infix so bare nouns elsewhere are unaffected
    for obj_hh, obj_kanji in (
        ("なべ", "鍋"), ("えいが", "映画"), ("ごはん", "ご飯"), ("すし", "寿司"),
        ("みず", "水"), ("おちゃ", "お茶"), ("ほん", "本"), ("まんが", "漫画"),
        ("ふく", "服"), ("かばん", "鞄"),
    ):
        content = content.replace(obj_hh + "のけいけん", obj_kanji + "の経験")
        content = content.replace(obj_hh + "の経験", obj_kanji + "の経験")
    for obj_hh, obj_kanji, v_hh, v_kanji in (
        ("なべ", "鍋", "たべた", "食べた"), ("ごはん", "ご飯", "たべた", "食べた"),
        ("すし", "寿司", "たべた", "食べた"), ("えいが", "映画", "みた", "見た"),
        ("みず", "水", "のんだ", "飲んだ"), ("おちゃ", "お茶", "のんだ", "飲んだ"),
        ("ほん", "本", "よんだ", "読んだ"), ("まんが", "漫画", "よんだ", "読んだ"),
    ):
        content = content.replace(obj_hh + "なんかい" + v_hh, obj_kanji + "を何回" + v_kanji)
        content = content.replace(obj_hh + "をなんかい" + v_hh, obj_kanji + "を何回" + v_kanji)
        content = content.replace(obj_hh + "何回" + v_hh, obj_kanji + "を何回" + v_kanji)
"""
src = src.replace(anchor, wave + anchor, 1)
open("memory_server.py","w").write(src)
print("patch1725 applied")
