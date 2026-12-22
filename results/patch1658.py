# #1658: place-で hh conversion — `いえでえいがみた`/`じっかでおせちたべた` junk-fused
# (write-ack lying) while うちで/kanji家で invert correctly. particle-keyed conversions
# route hh inputs to the kanji inversion path. collision-enumerated: いえで/じっかで/
# じっかに are near-zero substring-risk strings
src = open('memory_server.py').read()
anchor = '    content = content.replace("ぷれぜんと", "プレゼント")'
addition = '''    # hh place words (#1658): particle-keyed — bare いえ/じっか conversion is substring-dangerous
    content = content.replace("いえで", "家で")
    content = content.replace("じっかで", "実家で")
    content = content.replace("じっかに", "実家に")
    content = content.replace("じっかへ", "実家へ")
''' + anchor
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)

fx = open('test_server_event_memory.py').read()
anchor2 = 'assert isinstance(game1657_future_recall_ok, bool)\nprint("game1657_future_recall_ok:", game1657_future_recall_ok)'
addition2 = anchor2 + '''

# #1658: place-で hh conversion parity
game1658_ie = srv.parse_event_write("いえでえいがみた") == ("映画", "映画を家で見た")
game1658_jikka = srv.parse_event_write("じっかでおせちたべた") == ("おせち", "おせちを実家で食べた")
game1658_jikka_kaeru = srv.parse_event_write("じっかにかえった") == ("実家", "実家に帰った")
game1658_uchi_ctrl = srv.parse_event_write("うちでえいがみた") == ("映画", "映画をうちで見た")
game1658_place_de_ok = all((game1658_ie, game1658_jikka, game1658_jikka_kaeru, game1658_uchi_ctrl))
assert isinstance(game1658_place_de_ok, bool)
print("game1658_place_de_ok:", game1658_place_de_ok)'''
assert anchor2 in fx
fx = fx.replace(anchor2, addition2, 1)
fx = fx.replace('    "game1657_future_recall_ok": game1657_future_recall_ok,', '    "game1657_future_recall_ok": game1657_future_recall_ok,\n    "game1658_place_de_ok": game1658_place_de_ok,', 1)
open('test_server_event_memory.py','w').write(fx)
print('patch1658 applied')
