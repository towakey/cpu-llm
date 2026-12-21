src = open('test_server_event_memory.py').read()
anchor = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(anchor) == 1
block = '''_copy1571 = __import__("copy")
game1571_saved = _copy1571.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("明日映画を見る予定")
game1571_redate_ack = post("いや、来週映画を見る予定")
game1571_redate_state = sorted({e for evs in srv.experience_index.values() for e in evs if isinstance(e, str)})
srv.experience_index.clear()
post("明日映画を見る予定")
post("いや、来週ドラマを見る予定")
game1571_objchg_state = sorted({e for evs in srv.experience_index.values() for e in evs if isinstance(e, str)})
srv.experience_index.clear()
srv.experience_index.update(game1571_saved)
game1571_ok = all((
    game1571_redate_ack == "はい。",
    game1571_redate_state == ["来週映画を見る予定"],
    game1571_objchg_state == ["明日ドラマを見る予定"],
))
''' + anchor
src = src.replace(anchor, block)
anchor2 = '    "game1570_year_aware_leap_validation_ok": game1570_ok,'
assert src.count(anchor2) == 1
src = src.replace(anchor2, anchor2 + '\n    "game1571_explicit_yotei_correction_redating_ok": game1571_ok,')
open('test_server_event_memory.py','w').write(src)
print('applied1571fixture')
