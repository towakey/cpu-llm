# #1634: hh seasonal object parity — ぷれぜんと/おぞに parse in kanji but hh inverts or
# drops (write-ack lying parity violation). same pre-pass conversion pattern as #1633
src = open('memory_server.py').read()
old = '        content = content.replace(hh_holiday, kanji_holiday)'
new = '''        content = content.replace(hh_holiday, kanji_holiday)
    # hh seasonal objects (#1634): kanji parses via the drop-wo/wo frames, hh inverts
    # or drops — parity violation write-ack lying
    content = content.replace("ぷれぜんと", "プレゼント")
    content = content.replace("おぞに", "お雑煮")'''
assert src.count(old) == 1
src = src.replace(old, new, 1)
open('memory_server.py', 'w').write(src)

fx = open('test_server_event_memory.py').read()
anchor = 'assert isinstance(game1633_holidayhh_ok, bool)\nprint("game1633_holidayhh_ok:", game1633_holidayhh_ok)'
addition = anchor + '''

# #1634: hh seasonal object pre-pass parity — ぷれぜんと/おぞに inversion lying closure
game1634_present = srv.parse_event_write("ぷれぜんとあげた") == ("プレゼント", "プレゼントをあげた")
game1634_present_moratta = srv.parse_event_write("ぷれぜんともらった") == ("プレゼント", "プレゼントをもらった")
game1634_ozoni = srv.parse_event_write("おぞにたべた") == ("お雑煮", "お雑煮を食べた")
game1634_xmas_present = srv.parse_event_write("くりすますぷれぜんともらった") is not None
game1634_seasonalobj_ok = all((game1634_present, game1634_present_moratta, game1634_ozoni, game1634_xmas_present))
assert isinstance(game1634_seasonalobj_ok, bool)
print("game1634_seasonalobj_ok:", game1634_seasonalobj_ok)'''
assert anchor in fx
fx = fx.replace(anchor, addition, 1)
fx = fx.replace('    "game1633_holidayhh_ok": game1633_holidayhh_ok,', '    "game1633_holidayhh_ok": game1633_holidayhh_ok,\n    "game1634_seasonalobj_ok": game1634_seasonalobj_ok,', 1)
open('test_server_event_memory.py', 'w').write(fx)
print('patch1634 applied')
