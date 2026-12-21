src = open('test_server_event_memory.py').read()
anchor = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(anchor) == 1
block = '''game1572_saved = _copy1486.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("明日映画を見る予定")
post("いや、正月に見る予定")
game1572_range_state = sorted({e for evs in srv.experience_index.values() for e in evs if isinstance(e, str)})
srv.experience_index.clear()
post("明日映画を見る予定")
post("いや、12月28日に見る予定")
game1572_digit_state = sorted({e for evs in srv.experience_index.values() for e in evs if isinstance(e, str)})
srv.experience_index.clear()
srv.experience_index.update(game1572_saved)
game1572_ok = all((
    game1572_range_state == ["正月映画を見る予定"],
    game1572_digit_state == ["12月28日映画を見る予定"],
))
game1573_ok = srv.days_until_query_answer("金曜日まであと何日？") is not None and srv.days_until_query_answer("土曜日まであと何日？") is not None
''' + anchor
src = src.replace(anchor, block)
anchor2 = '    "game1571_explicit_yotei_correction_redating_ok": game1571_ok,'
assert src.count(anchor2) == 1
src = src.replace(anchor2, anchor2 + '\n    "game1572_ni_residue_correction_redating_ok": game1572_ok,\n    "game1573_weekday_countdown_ok": game1573_ok,')
open('test_server_event_memory.py','w').write(src)
print('applied1572fixture')
