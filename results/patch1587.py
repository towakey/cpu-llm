src = open('memory_server.py').read()
# EVENT_TIME_WORDS: add hiragana seasonal variants (established pattern: きのう/キノウ etc)
old = '"ハロウィン", "冬至", "正月", "お正月",'
assert src.count(old) == 1
new = '"ハロウィン", "冬至", "正月", "お正月", "しょうがつ", "おしょうがつ", "おおみそか", "くりすます", "くりすますいぶ",'
src = src.replace(old, new)
# canonical mappings
old2 = '''    if time_word == "大晦日":
        return "12月31日"
    if time_word == "クリスマス":
        return "12月25日"
    if time_word == "クリスマスイブ":
        return "12月24日"'''
assert src.count(old2) == 1
new2 = '''    if time_word in ("大晦日", "おおみそか"):
        return "12月31日"
    if time_word in ("クリスマス", "くりすます"):
        return "12月25日"
    if time_word in ("クリスマスイブ", "くりすますいぶ"):
        return "12月24日"
    if time_word == "しょうがつ":
        return "正月"
    if time_word == "おしょうがつ":
        return "お正月"'''
src = src.replace(old2, new2)
# weekday hiragana variants: recognition via EVENT_TIME_WORDS + canonicalize to kanji weekday
# at canonical_time_word entry so week_compound_date resolves digits uniformly
old3 = '"しょうがつ", "おしょうがつ", "おおみそか", "くりすます", "くりすますいぶ",'
assert src.count(old3) == 1
new3 = '"しょうがつ", "おしょうがつ", "おおみそか", "くりすます", "くりすますいぶ", "げつようび", "かようび", "すいようび", "もくようび", "きんようび", "どようび", "にちようび",'
src = src.replace(old3, new3)
old4 = """def canonical_time_word(time_word, future=False):
    if not time_word:
        return """""
assert src.count(old4) == 1
new4 = """EVENT_HIRAGANA_WEEKDAY_ALIASES = {
    "げつようび": "月曜日", "かようび": "火曜日", "すいようび": "水曜日", "もくようび": "木曜日",
    "きんようび": "金曜日", "どようび": "土曜日", "にちようび": "日曜日",
}


def canonical_time_word(time_word, future=False):
    if not time_word:
        return ""
    time_word = EVENT_HIRAGANA_WEEKDAY_ALIASES.get(time_word, time_word)"""
src = src.replace(old4, new4)

open('memory_server.py','w').write(src)
print('applied1587')
