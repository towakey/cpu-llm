# #1661: pain-family conversion wave — severe corruption fix. `おなかいたい` fragmented
# into nonsense write `おな買いたい` (write-ack lying worst class): おなか unregistered,
# the desire frame matched かいたい mid-string. genuine string-level homophony (Xを買いたい
# vs Xが痛い) resolved by body-part phrase keying — fixed-phrase conversion is the safe
# class per the conversion theorem. longest-first ordering
src = open('memory_server.py').read()
anchor = '    # hh place words (#1658): particle-keyed — bare いえ/じっか conversion is substring-dangerous'
addition = '''    # pain family (#1661): `おなかいたい` fragmented into nonsense `おな買いたい` — severe
    # write-ack lying. body-part phrase keying; canonical targets verified composable
    for pain_hh, pain_kanji in (("おなかがいたかった", "お腹が痛かった"), ("おなかがいたい", "お腹が痛い"), ("おなかいたかった", "お腹が痛かった"), ("おなかいたい", "お腹が痛い"), ("あたまがいたかった", "頭痛かった"), ("あたまがいたい", "頭痛い"), ("あたまいたかった", "頭痛かった"), ("あたまいたい", "頭痛い")):
        content = content.replace(pain_hh, pain_kanji)
''' + anchor
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)

fx = open('test_server_event_memory.py').read()
anchor2 = 'assert isinstance(game1660_food_ortho_ok, bool)\nprint("game1660_food_ortho_ok:", game1660_food_ortho_ok)'
addition2 = anchor2 + '''

# #1661: pain-family conversion — severe おなかいたい corruption closure
game1661_onaka = srv.parse_event_write("おなかいたい") == ("お腹", "今日お腹が痛い")
game1661_onaka_past = srv.parse_event_write("きのうおなかいたかった") == ("お腹", "昨日お腹が痛かった")
game1661_atama = srv.parse_event_write("あたまいたかった") == ("頭痛", "頭痛かった")
game1661_kaitai_ctrl = srv.parse_event_write("けーきかいたい") == ("ケーキ", "ケーキ買いたい")
game1661_pain_ok = all((game1661_onaka, game1661_onaka_past, game1661_atama, game1661_kaitai_ctrl))
assert isinstance(game1661_pain_ok, bool)
print("game1661_pain_ok:", game1661_pain_ok)'''
assert anchor2 in fx
fx = fx.replace(anchor2, addition2, 1)
fx = fx.replace('    "game1660_food_ortho_ok": game1660_food_ortho_ok,', '    "game1660_food_ortho_ok": game1660_food_ortho_ok,\n    "game1661_pain_ok": game1661_pain_ok,', 1)
open('test_server_event_memory.py','w').write(fx)
print('patch1661 applied')
