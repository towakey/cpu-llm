# #1622 fixture — あす casual hh 明日 registration (apply with patch1622 after battery382)
src = open('test_server_event_memory.py').read()
anchor = '''assert isinstance(game1621_hh_timeword_wave2_ok, bool)
print("game1621_hh_timeword_wave2_ok:", game1621_hh_timeword_wave2_ok)'''
addition = anchor + '''

# #1622: あす (casual hh 明日) — unregistered hh writes fused it into junk topics
# (`あす映画`) — write-ack lying. kanji 明日 control works; ねんまつ/げつまつ stay
# excluded (pin lesson 28 / uniform kanji-level design gap)
game1622_asu_plan = srv.parse_event_write("あすえいがをみるよてい") == ("映画", "明日映画を見る予定")
game1622_asu_ctrl_kanji = srv.parse_event_write("明日映画を見る予定") == ("映画", "明日映画を見る予定")
game1622_asu_ok = all((
    game1622_asu_plan,
    game1622_asu_ctrl_kanji,
))
assert isinstance(game1622_asu_ok, bool)
print("game1622_asu_ok:", game1622_asu_ok)'''
assert anchor in src
src = src.replace(anchor, addition, 1)
src = src.replace('    "game1621_hh_timeword_wave2_ok": game1621_hh_timeword_wave2_ok,', '    "game1621_hh_timeword_wave2_ok": game1621_hh_timeword_wave2_ok,\n    "game1622_asu_ok": game1622_asu_ok,', 1)
open('test_server_event_memory.py','w').write(src)
print('fixture1622 added')
