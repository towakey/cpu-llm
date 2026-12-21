src = open('test_server_event_memory.py').read()
anchor = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(anchor) == 1
block = '''game1570_nonleap_digit = srv.parse_event_write("2025年2月29日に泳いだ")
game1570_leap_digit = srv.parse_event_write("2024年2月29日に泳いだ")
game1570_nonleap_rel = srv.parse_event_write("2027年2月29日に泳いだ")
game1570_ok = all((
    game1570_nonleap_digit is None,
    game1570_leap_digit is not None,
    game1570_nonleap_rel is None,
))
''' + anchor
src = src.replace(anchor, block)
anchor2 = '    "game1569_range_weekday_span_ok": game1569_ok,'
assert src.count(anchor2) == 1
src = src.replace(anchor2, anchor2 + '\n    "game1570_year_aware_leap_validation_ok": game1570_ok,')
open('test_server_event_memory.py','w').write(src)
print('applied1570fixture')
