src = open('test_server_event_memory.py').read()
old = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(old) == 1
fixture = '''game1594_neggayo = srv.parse_event_write("昨日およがなかった")
game1594_neg_kanji_ctrl = srv.parse_event_write("昨日泳がなかった")
game1594_neg_nena = srv.parse_event_write("昨日ねなかった")
game1594_neg_hashira = srv.parse_event_write("昨日はしらなかった")
game1594_exist_ctrl = srv.parse_event_write("昨日お金がなかった")
game1594_exist_time = srv.parse_event_write("昨日時間がなかった")
game1594_hataraka = srv.parse_event_write("昨日はたらなかった")
# existence-negative verb collision closure: およがなかった is verb morphology (did not
# swim), never "there was no およ"; legitimate existence negatives stay intact
game1594_ok = all((
    game1594_neggayo == ("泳ぎ", "昨日泳がなかった"),
    game1594_neg_kanji_ctrl == ("泳ぎ", "昨日泳がなかった"),
    game1594_neg_nena == ("寝", "昨日寝なかった"),
    game1594_neg_hashira == ("走り", "昨日走らなかった"),
    game1594_exist_ctrl == ("お金", "昨日お金がなかった"),
    game1594_exist_time == ("時間", "昨日時間がなかった"),
    game1594_hataraka == ("働き", "昨日働かなかった"),
))
srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
src = src.replace(old, fixture, 1)
old2 = '''    "game1593_intransitive_hiragana_ok": game1593_ok,'''
assert src.count(old2) == 1
src = src.replace(old2, old2 + '\n    "game1594_negative_hiragana_ok": game1594_ok,')
open('test_server_event_memory.py','w').write(src)
import ast; ast.parse(open('test_server_event_memory.py').read())
print('fixture applied')
