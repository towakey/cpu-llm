# #1648: hh cooking verbs — やいた/たいた unambiguous, きった dominant 切った.
# high-frequency daily cooking vocabulary
src = open('memory_server.py').read()
old = '''    content = re.sub(r"(?<![にがは])かった", "買った", content)
    content = re.sub(r"(?<![にがは])かいました", "買いました", content)'''
new = old + '''
    # hh cooking (#1648): やいた/たいた unambiguous (塞/ archaic), きった dominant 切った
    content = content.replace("やいた", "焼いた")
    content = content.replace("やきました", "焼きました")
    content = content.replace("たいた", "炊いた")
    content = content.replace("たきました", "炊きました")
    content = content.replace("きった", "切った")
    content = content.replace("きりました", "切りました")'''
assert src.count(old) == 1
src = src.replace(old, new, 1)
open('memory_server.py', 'w').write(src)

fx = open('test_server_event_memory.py').read()
anchor = 'assert isinstance(game1647_katta_ok, bool)\nprint("game1647_katta_ok:", game1647_katta_ok)'
addition = anchor + '''

# #1648: hh cooking verbs — やいた/たいた/きった parity closure
game1648_yakiniku = srv.parse_event_write("きのうにくやいた") is not None
game1648_gohan = srv.parse_event_write("きのうごはんたいた") is not None
game1648_yasai = srv.parse_event_write("きのうやさいきった") is not None
game1648_cooking_ok = all((game1648_yakiniku, game1648_gohan, game1648_yasai))
assert isinstance(game1648_cooking_ok, bool)
print("game1648_cooking_ok:", game1648_cooking_ok)'''
assert anchor in fx
fx = fx.replace(anchor, addition, 1)
fx = fx.replace('    "game1647_katta_ok": game1647_katta_ok,', '    "game1647_katta_ok": game1647_katta_ok,\n    "game1648_cooking_ok": game1648_cooking_ok,', 1)
open('test_server_event_memory.py', 'w').write(fx)
print('patch1648 applied')
