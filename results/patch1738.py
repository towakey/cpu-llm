src = open('memory_server.py').read()
wave = '''    # #1738: digit-count infix writes — `なべ2かいたべた` merged the count into the object
    # (topic `なべ2かい` garbage, write-ack lying). kanji `鍋を2回食べた` parses cleanly.
    # keyed on object+digit+verb adjacency — floor usage `3かいにいった` has に intervening
    # so it never matches this shape (game1604 floor pin safe)
    for obj1738_hh, obj1738_kanji in (
        ("なべ", "鍋"), ("ごはん", "ご飯"), ("えいが", "映画"), ("すし", "寿司"),
        ("ぱん", "パン"), ("らーめん", "ラーメン"), ("うどん", "うどん"), ("そば", "そば"),
        ("かれー", "カレー"), ("おこのみやき", "お好み焼き"), ("ぎゅうにゅう", "牛乳"),
    ):
        for v1738_hh, v1738_kanji in (("たべた", "食べた"), ("みた", "見た"), ("のんだ", "飲んだ"), ("いった", "行った")):
            content = re.sub(
                re.escape(obj1738_hh) + "([0-9０-９一二三四五六七八九十])かい" + re.escape(v1738_hh),
                lambda m, o=obj1738_kanji, vk=v1738_kanji: o + "を" + m.group(1) + "回" + vk,
                content,
            )
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1738 applied')
