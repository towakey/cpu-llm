src = open('test_server_event_memory.py').read()
anchor = '''srv.experience_index.clear()
srv.experience_index.update(game1561_saved)'''
assert src.count(anchor) == 1
block = '''game1576_saved = _copy1486.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
srv.store_event_object("映画", "来週映画を見る予定") if hasattr(srv, "store_event_object") else None
game1576_verbphrase = srv.days_until_query_answer("映画を見るまであと何日？") or ""
game1576_bare = srv.days_until_query_answer("映画まであと何日？") or ""
srv.experience_index.clear()
srv.experience_index.update(game1576_saved)
game1576_ok = all((
    game1576_verbphrase.startswith("映画まであと"),
    game1576_bare == game1576_verbphrase,
))
''' + anchor
src = src.replace(anchor, block)
anchor2 = '    "game1575_touji_registration_ok": game1575_ok,'
assert src.count(anchor2) == 1
src = src.replace(anchor2, anchor2 + '\n    "game1576_verbphrase_countdown_ok": game1576_ok,')
open('test_server_event_memory.py','w').write(src)
import ast; ast.parse(src)
print('fixture ok')
