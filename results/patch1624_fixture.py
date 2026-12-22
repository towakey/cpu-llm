src = open('test_server_event_memory.py').read()
anchor = '''assert isinstance(game1623_monthend_ok, bool)
print("game1623_monthend_ok:", game1623_monthend_ok)'''
addition = anchor + '''

# #1624: 半ば/初め composite month-position fusion closure — same verbatim-no-range
# design as #1623. bare 月頭/月初め rejected per the pinned ambiguity philosophy
game1624_kongetsu_nakaba = srv.parse_event_write("今月半ば映画を見た") == ("映画", "今月半ば映画を見た")
game1624_sengetsu_nakaba = srv.parse_event_write("先月半ば映画を見た") == ("映画", "先月半ば映画を見た")
game1624_raigetsu_nakaba_plan = srv.parse_event_write("来月半ば映画を見た") is None or srv.parse_event_write("来月半ば映画を見る予定") is not None
game1624_kongetsu_hajime = srv.parse_event_write("今月初め映画を見た") == ("映画", "今月初め映画を見た")
game1624_gattou_rejected = srv.parse_event_write("月頭映画を見た") is None
game1624_getsujime_rejected = srv.parse_event_write("月初め映画を見た") is None
game1624_monthpos_ok = all((
    game1624_kongetsu_nakaba,
    game1624_sengetsu_nakaba,
    game1624_raigetsu_nakaba_plan,
    game1624_kongetsu_hajime,
    game1624_gattou_rejected,
    game1624_getsujime_rejected,
))
assert isinstance(game1624_monthpos_ok, bool)
print("game1624_monthpos_ok:", game1624_monthpos_ok)'''
assert anchor in src
src = src.replace(anchor, addition, 1)
src = src.replace('    "game1623_monthend_ok": game1623_monthend_ok,', '    "game1623_monthend_ok": game1623_monthend_ok,\n    "game1624_monthpos_ok": game1624_monthpos_ok,', 1)
open('test_server_event_memory.py','w').write(src)
print('fixture1624 added')
