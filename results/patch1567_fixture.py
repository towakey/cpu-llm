src = open('test_server_event_memory.py').read()
anchor = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(anchor) == 1
block = '''game1567_fwdate = srv.parse_event_write("１２月２５日に映画を見た")
game1567_fwquantity = srv.parse_event_write("昨日２５メートル泳いだ")
game1567_fwmixed = srv.parse_event_write("１２月２５日に２時間泳いだ")
game1567_ok = all((
    game1567_fwdate == ("映画", "12月25日映画を見た"),
    game1567_fwquantity == ("泳ぎ", "昨日２５メートル泳いだ"),
    game1567_fwmixed == ("泳ぎ", "12月25日２時間泳いだ"),
))
game1568_xmas_wd = srv.weekday_query_answer("クリスマスは何曜日？")
game1568_today_wd = srv.weekday_query_answer("今日は何曜日？")
game1568_ok = all((
    game1568_xmas_wd is not None and game1568_xmas_wd == "クリスマスは" + "月火水木金土日"[__import__("datetime").date(2026, 12, 25).weekday()] + "曜日です。" if srv.current_date().year == 2026 and srv.current_date() < __import__("datetime").date(2026, 12, 25) else game1568_xmas_wd is not None,
    game1568_today_wd is not None,
))
''' + anchor
src = src.replace(anchor, block)
anchor2 = '    "game1566_da_euphony_reduplicated_guard_ok": game1566_ok,'
assert src.count(anchor2) == 1
src = src.replace(anchor2, anchor2 + '\n    "game1567_fullwidth_calendar_digit_ok": game1567_ok,\n    "game1568_holiday_weekday_future_directed_ok": game1568_ok,')
open('test_server_event_memory.py','w').write(src)
print('applied1567fixture')
