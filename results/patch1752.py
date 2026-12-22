src = open('memory_server.py').read()
old = '''    for meal_hh, meal_kanji in (("あさごはん", "朝ご飯"), ("ひるごはん", "昼ご飯"), ("ばんごはん", "晩ご飯")):
        content = content.replace(meal_hh + "たべなかった", meal_kanji + "を食べなかった")
        content = content.replace(meal_hh + "をたべなかった", meal_kanji + "を食べなかった")
        content = content.replace(meal_hh + "たべない", meal_kanji + "を食べない")
        content = content.replace(meal_hh + "をたべない", meal_kanji + "を食べない")'''
new = old + '''
    # #1752: bare meal-compound conversion — verb-collocation keys alone leave the
    # time-frame usage (あさごはんにパン食べた = "at breakfast") unconverted, inverting
    # into mixed-script surfaces. the compounds are unambiguous full words; positioned
    # before the ごはん→ご飯 conversion so ordering is safe either way
    for meal2_hh, meal2_kanji in (("あさごはん", "朝ご飯"), ("ひるごはん", "昼ご飯"), ("ばんごはん", "晩ご飯")):
        content = content.replace(meal2_hh, meal2_kanji)'''
assert old in src
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('patch1752 applied')
