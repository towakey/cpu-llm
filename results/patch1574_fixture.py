src = open('test_server_event_memory.py').read()
anchor = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(anchor) == 1
block = '''game1574_saved = _copy1486.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("来週旅行に行く予定")
post("いや、再来週旅行に行く予定")
game1574_dest_state = sorted({e for evs in srv.experience_index.values() for e in evs if isinstance(e, str)})
srv.experience_index.clear()
post("明日母と泳ぐ予定")
post("いや、来週母と泳ぐ予定")
game1574_comp_state = sorted({e for evs in srv.experience_index.values() for e in evs if isinstance(e, str)})
srv.experience_index.clear()
srv.experience_index.update(game1574_saved)
game1574_ok = all((
    game1574_dest_state == ["再来週旅行に行く予定"],
    game1574_comp_state == ["来週母と泳ぐ予定"],
))
''' + anchor
src = src.replace(anchor, block)
anchor2 = '    "game1573_weekday_countdown_ok": game1573_ok,'
assert src.count(anchor2) == 1
src = src.replace(anchor2, anchor2 + '\n    "game1574_restatement_redating_ok": game1574_ok,')
open('test_server_event_memory.py','w').write(src)
print('applied1574fixture')
