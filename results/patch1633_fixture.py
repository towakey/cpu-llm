src = open('test_server_event_memory.py').read()
anchor = '''assert isinstance(game1632_hhparity_ok, bool)
print("game1632_hhparity_ok:", game1632_hhparity_ok)'''
addition = anchor + '''

# #1633: hh holiday orthography pre-pass — おぼん/たんじょうび/ねんまつねんし/GW hh
# variants fused into junk while kanji stripped/resolved (parity violation write-ack
# lying). upstream conversion gives kanji-path parity by construction. strip list
# extended to ひなまつり/シルバーウィーク (uniform kanji corruption same class).
# `ひなまつりに` に-form stays fused — uniform kanji-level adjunct-path gap, documented
game1633_obon_bare = srv.parse_event_write("おぼんえいがをみた") == ("映画", "映画を見た")
game1633_obon_ni = srv.parse_event_write("おぼんにえいがをみた") == ("映画", "映画をお盆に見た")
game1633_tanjoubi_ni = srv.parse_event_write("たんじょうびにえいがをみた") == ("映画", "映画を誕生日に見た")
game1633_nenmatsunenshi = srv.parse_event_write("ねんまつねんしえいがをみた") == ("映画", "映画を見た")
game1633_gw_bare = srv.parse_event_write("ごーるでんうぃーくえいがをみた") == ("映画", "映画を見た")
game1633_hinamatsuri_bare = srv.parse_event_write("ひなまつり映画を見た") == ("映画", "映画を見た")
game1633_silverweek_bare = srv.parse_event_write("シルバーウィーク映画を見た") == ("映画", "映画を見た")
game1633_xmas_ctrl = srv.parse_event_write("くりすますにけーきたべた") == ("ケーキ", "12月25日ケーキを食べた")
game1633_holidayhh_ok = all((
    game1633_obon_bare,
    game1633_obon_ni,
    game1633_tanjoubi_ni,
    game1633_nenmatsunenshi,
    game1633_gw_bare,
    game1633_hinamatsuri_bare,
    game1633_silverweek_bare,
    game1633_xmas_ctrl,
))
assert isinstance(game1633_holidayhh_ok, bool)
print("game1633_holidayhh_ok:", game1633_holidayhh_ok)'''
assert anchor in src
src = src.replace(anchor, addition, 1)
src = src.replace('    "game1632_hhparity_ok": game1632_hhparity_ok,', '    "game1632_hhparity_ok": game1632_hhparity_ok,\n    "game1633_holidayhh_ok": game1633_holidayhh_ok,', 1)
open('test_server_event_memory.py','w').write(src)
print('fixture1633 added')
