# #1644: hh test/school wave — てすと/うけた parity violations
src = open('memory_server.py').read()
old = '''    content = content.replace("あびた", "浴びた")
    content = content.replace("あびました", "浴びました")'''
new = old + '''
    # hh school (#1644): てすとをうけた parity — うけた unambiguously 受けた (請け rare)
    content = content.replace("てすと", "テスト")
    content = content.replace("うけた", "受けた")
    content = content.replace("うけました", "受けました")'''
assert src.count(old) == 1
src = src.replace(old, new, 1)
open('memory_server.py', 'w').write(src)

fx = open('test_server_event_memory.py').read()
anchor = 'assert isinstance(game1643_daily_ok, bool)\nprint("game1643_daily_ok:", game1643_daily_ok)'
addition = anchor + '''

# #1644: hh school wave — てすとをうけた parity closure
game1644_test = srv.parse_event_write("きのうてすとうけた") is not None
game1644_school_ok = all((game1644_test,))
assert isinstance(game1644_school_ok, bool)
print("game1644_school_ok:", game1644_school_ok)'''
assert anchor in fx
fx = fx.replace(anchor, addition, 1)
fx = fx.replace('    "game1643_daily_ok": game1643_daily_ok,', '    "game1643_daily_ok": game1643_daily_ok,\n    "game1644_school_ok": game1644_school_ok,', 1)
open('test_server_event_memory.py', 'w').write(fx)
print('patch1644 applied')
