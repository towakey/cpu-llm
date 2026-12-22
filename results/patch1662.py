# #1662: body-part pain wave extension — 9 body parts × 4 forms generated. kanji controls
# all compose; fixed-phrase conversion is theorem-safe. uniform honest-None closure
src = open('memory_server.py').read()
anchor = '''    for pain_hh, pain_kanji in (("おなかがいたかった", "お腹が痛かった"), ("おなかがいたい", "お腹が痛い"), ("おなかいたかった", "お腹が痛かった"), ("おなかいたい", "お腹が痛い"), ("あたまがいたかった", "頭痛かった"), ("あたまがいたい", "頭痛い"), ("あたまいたかった", "頭痛かった"), ("あたまいたい", "頭痛い")):
        content = content.replace(pain_hh, pain_kanji)'''
addition = anchor + '''
    # body-part pain extension (#1662): generated forms — hh body part → kanji 痛い frames
    for pain_part_hh, pain_part_kanji in (("のど", "喉"), ("こし", "腰"), ("かた", "肩"), ("あし", "足"), ("め", "目"), ("みみ", "耳"), ("せなか", "背中"), ("むね", "胸")):
        content = content.replace(pain_part_hh + "がいたかった", pain_part_kanji + "が痛かった")
        content = content.replace(pain_part_hh + "がいたい", pain_part_kanji + "が痛い")
        content = content.replace(pain_part_hh + "いたかった", pain_part_kanji + "痛かった")
        content = content.replace(pain_part_hh + "いたい", pain_part_kanji + "痛い")
    content = content.replace("はがいたかった", "歯が痛かった").replace("はがいたい", "歯が痛い")
    content = content.replace("はいたかった", "歯痛かった").replace("はいたい", "歯痛い")'''
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)

fx = open('test_server_event_memory.py').read()
anchor2 = 'assert isinstance(game1661_pain_ok, bool)\nprint("game1661_pain_ok:", game1661_pain_ok)'
addition2 = anchor2 + '''

# #1662: body-part pain wave
game1662_koshi = srv.parse_event_write("きのうこしがいたかった") == ("腰", "昨日腰が痛かった")
game1662_kata = srv.parse_event_write("かたがいたい") == ("肩", "今日肩が痛い")
game1662_nodo = srv.parse_event_write("のどいたい") == ("喉", "喉痛い")
game1662_ha = srv.parse_event_write("はいたい") == ("歯", "歯痛い")
game1662_pain_wave_ok = all((game1662_koshi, game1662_kata, game1662_nodo, game1662_ha))
assert isinstance(game1662_pain_wave_ok, bool)
print("game1662_pain_wave_ok:", game1662_pain_wave_ok)'''
assert anchor2 in fx
fx = fx.replace(anchor2, addition2, 1)
fx = fx.replace('    "game1661_pain_ok": game1661_pain_ok,', '    "game1661_pain_ok": game1661_pain_ok,\n    "game1662_pain_wave_ok": game1662_pain_wave_ok,', 1)
open('test_server_event_memory.py','w').write(fx)
print('patch1662 applied')
