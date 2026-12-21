src = open('memory_server.py').read()
anchor = '''def canonical_event_topic(topic):
    topic = strip_event_lead_adverb(topic)'''
assert src.count(anchor) == 1
new = '''# unambiguous everyday-noun orthography: a hiragana write (`みずをのんだ`) and a kanji query
# (`水を飲んだ？`) are the SAME word — without canonicalization the topic index keys diverge
# and the kanji query falsely denies the memory (write-ack lying, scan1565). closed lexicon:
# unambiguous readings only — はな(花/鼻)・かぜ(風/風邪)・あめ(雨/飴)・ひ(日/火) are excluded
# because normalizing would pick a meaning the user did not write (same design as かいた/ひいた)
EVENT_TOPIC_ORTHOGRAPHY = {
    "みず": "水", "ほん": "本", "さかな": "魚", "にく": "肉", "やさい": "野菜",
    "くだもの": "果物", "ねこ": "猫", "いぬ": "犬", "とり": "鳥", "むし": "虫",
    "そら": "空", "ゆき": "雪", "うみ": "海", "やま": "山", "かわ": "川",
    "もり": "森", "ほし": "星", "おかし": "お菓子", "たまご": "卵", "ぱん": "パン",
}

def canonical_event_topic(topic):
    topic = strip_event_lead_adverb(topic)
    if topic in EVENT_TOPIC_ORTHOGRAPHY:
        topic = EVENT_TOPIC_ORTHOGRAPHY[topic]'''
src = src.replace(anchor, new)
open('memory_server.py','w').write(src)
print('applied1578')
