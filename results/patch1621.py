# #1621: hh time-word fusion closure wave 2 — こんしゅうまつ/せんしゅうまつ/らいしゅうまつ
# (qualified weekend hh), このまえ/さいきん/せんせんげつ/ちょっとまえ/すこしまえ
# homophone-free registrations. bare しゅうまつ deliberately excluded (kanji bare 週末
# is pinned non-registration). bare むかし excluded (昔話 compound collision pin).
# ordering: まつ-suffixed forms must precede their しゅう prefix siblings in alternation
src = open('memory_server.py').read()

old1 = '"けさ", "せんげつ", "せんしゅう", "せんせんしゅう",'
new1 = '"けさ", "せんげつ", "こんしゅうまつ", "せんしゅうまつ", "らいしゅうまつ", "せんしゅう", "せんせんしゅう", "せんせんげつ", "このまえ", "さいきん", "ちょっとまえ", "すこしまえ",'
assert src.count(old1) == 1, 'anchor1 ' + str(src.count(old1))
src = src.replace(old1, new1, 1)

old2 = '''    if time_word == "せんせんしゅう":
        return "先々週"'''
new2 = '''    if time_word == "せんせんしゅう":
        return "先々週"
    if time_word == "せんせんげつ":
        return "先々月"
    if time_word == "こんしゅうまつ":
        return "今週末"
    if time_word == "せんしゅうまつ":
        return "先週末"
    if time_word == "らいしゅうまつ":
        return "来週末"
    if time_word == "このまえ":
        return "この前"
    if time_word == "さいきん":
        return "最近"
    if time_word == "ちょっとまえ":
        return "ちょっと前"
    if time_word == "すこしまえ":
        return "少し前"'''
assert src.count(old2) == 1, 'anchor2 ' + str(src.count(old2))
src = src.replace(old2, new2, 1)
open('memory_server.py','w').write(src)
print('applied')
