# #1667: weather conversion mini-wave — あつかった missing from hira adjectives; winter-
# seasonal ゆきふった/あめふった phrase-keyed (降/振 homophony resolved by the weather
# object; あめ standalone stays homophone-excluded but あめふった is unambiguously 雨)
src = open('memory_server.py').read()
old_hira = '''        ("はずかしかった", "恥ずかしかった"), ("めずらしかった", "珍しかった"), ("うるさかった", "うるさかった"),'''
new_hira = '''        ("はずかしかった", "恥ずかしかった"), ("めずらしかった", "珍しかった"), ("うるさかった", "うるさかった"),
        ("あつかった", "暑かった"),'''
assert src.count(old_hira) == 1
src = src.replace(old_hira, new_hira, 1)
old_hira2 = '''        ("はずかしい", "恥ずかしい"), ("めずらしい", "珍しい"), ("うるさい", "うるさい"),'''
new_hira2 = '''        ("はずかしい", "恥ずかしい"), ("めずらしい", "珍しい"), ("うるさい", "うるさい"),
        ("あつい", "暑い"),'''
assert src.count(old_hira2) == 1
src = src.replace(old_hira2, new_hira2, 1)
# weather phrase conversions in the pre-pass
anchor = '    content = content.replace("びでおつわ", "ビデオ通話")'
addition = '''    # weather phrases (#1667): 降/振 homophony resolved by object keying
    content = content.replace("ゆきふった", "雪が降った")
    content = content.replace("ゆきがふった", "雪が降った")
    content = content.replace("あめふった", "雨が降った")
    content = content.replace("あめがふった", "雨が降った")
''' + anchor
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)

fx = open('test_server_event_memory.py').read()
anchor2 = 'assert isinstance(game1666_kara_adjunct_ok, bool)\nprint("game1666_kara_adjunct_ok:", game1666_kara_adjunct_ok)'
addition2 = anchor2 + '''

# #1667: weather conversion mini-wave
game1667_atsui = srv.parse_event_write("きのうあつかった") is not None
game1667_yuki = srv.parse_event_write("きのうゆきふった") == ("雪", "昨日雪が降った")
game1667_ame = srv.parse_event_write("きのうあめふった") == ("雨", "昨日雨が降った")
game1667_weather_ok = all((game1667_atsui, game1667_yuki, game1667_ame))
assert isinstance(game1667_weather_ok, bool)
print("game1667_weather_ok:", game1667_weather_ok)'''
assert anchor2 in fx
fx = fx.replace(anchor2, addition2, 1)
fx = fx.replace('    "game1666_kara_adjunct_ok": game1666_kara_adjunct_ok,', '    "game1666_kara_adjunct_ok": game1666_kara_adjunct_ok,\n    "game1667_weather_ok": game1667_weather_ok,', 1)
open('test_server_event_memory.py','w').write(fx)
print('patch1667 applied')
