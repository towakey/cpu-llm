src = open('memory_server.py').read()
anchor = '''        content = content.replace(dest_kanji + "にいくよてい", dest_kanji + "に行く予定")
        content = content.replace(dest_kanji + "いくよてい", dest_kanji + "に行く予定")
'''
assert src.count(anchor) == 1
addition = anchor + '''        # #1722: bare-verb query forms — after the plan keys (いくよてい contains いく
        # as a prefix; plan conversion consumes it first). closes the hh verb-form query
        # parity gap: kanji `新年会に行く？` verified but hh `しんねんかいいく？` false-denied.
        # negative いかない/いかなかった safe — no いく substring
        content = content.replace(dest_hh + "にいく", dest_kanji + "に行く")
        content = content.replace(dest_hh + "いく", dest_kanji + "に行く")
        content = content.replace(dest_kanji + "にいく", dest_kanji + "に行く")
        content = content.replace(dest_kanji + "いく", dest_kanji + "に行く")
'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1722 applied')
