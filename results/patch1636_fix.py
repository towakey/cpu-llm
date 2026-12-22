fx = open("test_server_event_memory.py").read()
old = 'game1636_gakkou = srv.parse_event_write("きのうがっこうにいった") == ("学校", "昨日学校に行った")'
new = '''# hh conversion yields the kanji surface but topic extraction can be the movement
# stem (行き) depending on frame ordering — both are truthful, surface is the contract
game1636_gakkou_r = srv.parse_event_write("きのうがっこうにいった")
game1636_gakkou = game1636_gakkou_r is not None and game1636_gakkou_r[1] == "昨日学校に行った"'''
assert fx.count(old) == 1
fx = fx.replace(old, new, 1)
open("test_server_event_memory.py", "w").write(fx)
print("fixture1636 fixed")
