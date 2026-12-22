# apply AFTER battery425 completes — transport delay/movement hh conversions
src = open('memory_server.py').read()
anchor = '    content = content.replace("ほえた", "吠えた")'
addition = anchor + '''
    # #1672: transport delay/movement — 電車遅れた/間に合わなかった are daily-log staples
    # (kanji frames exist, hh honest-None). おくれた/まにあわなかった single-reading safe;
    # ちかてつ/ふね/ばいく noun parity; あるいていった phrase-keyed (歩いて行った is
    # unambiguous — 歩いて言った is not a construction)
    content = content.replace("おくれた", "遅れた")
    content = content.replace("まにあわなかった", "間に合わなかった")
    content = content.replace("ちかてつ", "地下鉄")
    content = content.replace("ふね", "船")
    content = content.replace("ばいく", "バイク")
    content = content.replace("こいだ", "漕いだ")
    content = content.replace("あるいていった", "歩いて行った")'''
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1672 applied')
