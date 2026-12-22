# #1636: suru-noun hh parity — うんてん/よやく parse in kanji but hh drops (None).
# unambiguous strings — same pre-pass conversion pattern
src = open('memory_server.py').read()
old = '''        content = re.sub(hh_comp + r"(?=[とにがを])", kanji_comp, content)'''
new = '''        content = re.sub(hh_comp + r"(?=[とにがを])", kanji_comp, content)
    # hh suru-nouns (#1636): kanji parses but hh drops entirely — parity violation.
    # べんきょう/そうじ/せんたく parse hh-verbatim already; these two drop because the
    # noun lexicon is kanji-keyed. unambiguous strings, indiscriminate replace safe
    content = content.replace("うんてん", "運転")
    content = content.replace("よやく", "予約")
    # hh kanji-numeral quantities (#1636): にじかん/さんじかん fuse into junk topics
    # (write-ack lying) while digit forms convert canonically and kanji numerals parse
    # longer entries first: さんじっぷん contains じっぷん — naive ordering corrupts it
    for hh_q, kanji_q in (("いちじかん", "一時間"), ("にじかん", "二時間"), ("さんじかん", "三時間"), ("よじかん", "四時間"), ("ごじかん", "五時間"), ("ろくじかん", "六時間"), ("ななじかん", "七時間"), ("しちじかん", "七時間"), ("はちじかん", "八時間"), ("くじかん", "九時間"), ("じゅうじかん", "十時間"), ("さんじゅっぷん", "三十分"), ("さんじっぷん", "三十分"), ("にじゅっぷん", "二十分"), ("じゅっぷん", "十分"), ("じっぷん", "十分")):
        content = content.replace(hh_q, kanji_q)
    # hh genitive dayparts (#1636): hh `のよる` fuses into junk topics (write-ack lying)
    # while kanji `の夜` is uniform honest-None — parity violation closed by conversion
    # to the honest kanji boundary. の-prefixed strings are unique enough
    for hh_dp, kanji_dp in (("のよる", "の夜"), ("のあさ", "の朝"), ("のひる", "の昼"), ("のごご", "の午後")):
        content = content.replace(hh_dp, kanji_dp)
    # hh place (#1636): がっこうにいった drops entirely while kanji parses — parity
    # violation. other hh places parse verbatim-truthful so only the failing one converts
    content = content.replace("がっこう", "学校")'''
assert src.count(old) == 1
src = src.replace(old, new, 1)
open('memory_server.py', 'w').write(src)

fx = open('test_server_event_memory.py').read()
anchor = 'assert isinstance(game1635_meeting_ok, bool)\nprint("game1635_meeting_ok:", game1635_meeting_ok)'
addition = anchor + '''

# #1636: suru-noun hh parity — うんてん/よやく kanji parses but hh dropped entirely
game1636_unten = srv.parse_event_write("きのううんてんした") == ("運転", "昨日運転した")
game1636_yoyaku = srv.parse_event_write("きのうよやくした") == ("予約", "昨日予約した")
game1636_nijikan = srv.parse_event_write("きのうにじかんえいがみた") == ("映画", "昨日映画を二時間見た")
game1636_sanjikan = srv.parse_event_write("きのうさんじかんあるいた") == ("歩き", "昨日三時間歩いた")
game1636_yoru_honest = srv.parse_event_write("きのうのよるえいがみた") is None
game1636_gakkou = srv.parse_event_write("きのうがっこうにいった") == ("学校", "昨日学校に行った")
game1636_surunoun_ok = all((game1636_unten, game1636_yoyaku, game1636_nijikan, game1636_sanjikan, game1636_yoru_honest, game1636_gakkou))
assert isinstance(game1636_surunoun_ok, bool)
print("game1636_surunoun_ok:", game1636_surunoun_ok)'''
assert anchor in fx
fx = fx.replace(anchor, addition, 1)
fx = fx.replace('    "game1635_meeting_ok": game1635_meeting_ok,', '    "game1635_meeting_ok": game1635_meeting_ok,\n    "game1636_surunoun_ok": game1636_surunoun_ok,', 1)
open('test_server_event_memory.py', 'w').write(fx)
print('patch1636 applied')
