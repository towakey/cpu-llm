src = open('test_server_event_memory.py').read()
anchor = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(anchor) == 1
block = '''game1569_shogatsu_wd = srv.weekday_query_answer("正月は何曜日？")
game1569_xmas_wd = srv.weekday_query_answer("クリスマスは何曜日？")
game1569_ok = all((
    game1569_shogatsu_wd is not None and "曜" in game1569_shogatsu_wd,
    game1569_xmas_wd is not None,
))
''' + anchor
src = src.replace(anchor, block)
anchor2 = '    "game1568_holiday_weekday_future_directed_ok": game1568_ok,'
assert src.count(anchor2) == 1
src = src.replace(anchor2, anchor2 + '\n    "game1569_range_weekday_span_ok": game1569_ok,')
open('test_server_event_memory.py','w').write(src)
print('applied1569fixture')
