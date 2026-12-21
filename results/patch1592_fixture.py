src = open('test_server_event_memory.py').read()
old = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(old) == 1
fixture = '''game1592_hira_obj = srv.parse_event_write("ほんをよまなきゃ")
game1592_kanji_ctrl = srv.parse_event_write("本を読まなきゃ")
game1592_fused = srv.parse_event_write("べんきょうしなきゃ")
game1592_fused_ctrl = srv.parse_event_write("勉強しなきゃ")
game1592_double = srv.parse_event_write("けーきをたべなきゃ")
game1592_dest = srv.parse_event_write("しごとにいかなきゃ")
# fused-stem guard: べんきょうしなきゃ must not split object=べんきょう+stem=し
game1592_ok = all((
    game1592_hira_obj == ("本", "本を読まなきゃ"),
    game1592_kanji_ctrl == ("本", "本を読まなきゃ"),
    game1592_fused == ("勉強", "勉強しなきゃ"),
    game1592_fused_ctrl == ("勉強", "勉強しなきゃ"),
    game1592_double == ("ケーキ", "ケーキを食べなきゃ"),
    game1592_dest == ("仕事", "仕事に行かなきゃ"),
))
srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
src = src.replace(old, fixture, 1)
old2 = '''    "game1591_desire_hiragana_ok": game1591_ok,'''
assert src.count(old2) == 1
src = src.replace(old2, old2 + '\n    "game1592_nakya_hiragana_ok": game1592_ok,')
open('test_server_event_memory.py','w').write(src)
import ast; ast.parse(open('test_server_event_memory.py').read())
print('fixture applied')
