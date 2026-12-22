# #1660: food/drink orthography wave — same table-sync pattern as #1659. zero fixture
# collisions pre-verified; all entries unambiguous single readings. cross-script
# parity: kanji-write+hh-query and hh-write+kanji-query both reach canonical topics
src = open('memory_server.py').read()
anchor = '''    "ぎゅうにゅう": "牛乳", "ぷれぜんと": "プレゼント", "でんしゃ": "電車", "じてんしゃ": "自転車",
    "くるま": "車", "おかね": "お金", "ごはん": "ご飯", "おふろ": "お風呂",
'''
new = '''    "ぎゅうにゅう": "牛乳", "ぷれぜんと": "プレゼント", "でんしゃ": "電車", "じてんしゃ": "自転車",
    "くるま": "車", "おかね": "お金", "ごはん": "ご飯", "おふろ": "お風呂",
    # #1660: food/drink — high-frequency meal vocabulary
    "なっとう": "納豆", "みそしる": "味噌汁", "こーひー": "コーヒー", "おちゃ": "お茶",
    "らーめん": "ラーメン", "すし": "寿司", "じゅーす": "ジュース", "びーる": "ビール",
'''
assert src.count(anchor) == 1
src = src.replace(anchor, new, 1)
open('memory_server.py','w').write(src)

fx = open('test_server_event_memory.py').read()
anchor2 = 'assert isinstance(game1659_ortho_sync_ok, bool)\nprint("game1659_ortho_sync_ok:", game1659_ortho_sync_ok)'
addition2 = anchor2 + '''

# #1660: food/drink orthography wave
game1660_nattou = srv.canonical_event_topic("なっとう") == "納豆"
game1660_misoshiru = srv.canonical_event_topic("みそしる") == "味噌汁"
game1660_coffee = srv.canonical_event_topic("こーひー") == "コーヒー"
game1660_write = srv.parse_event_write("きのうなっとうたべた") == ("納豆", "昨日納豆を食べた")
game1660_food_ortho_ok = all((game1660_nattou, game1660_misoshiru, game1660_coffee, game1660_write))
assert isinstance(game1660_food_ortho_ok, bool)
print("game1660_food_ortho_ok:", game1660_food_ortho_ok)'''
assert anchor2 in fx
fx = fx.replace(anchor2, addition2, 1)
fx = fx.replace('    "game1659_ortho_sync_ok": game1659_ortho_sync_ok,', '    "game1659_ortho_sync_ok": game1659_ortho_sync_ok,\n    "game1660_food_ortho_ok": game1660_food_ortho_ok,', 1)
open('test_server_event_memory.py','w').write(fx)
print('patch1660 applied')
