# #1651: companion で-grouping parity — かぞくで fusion corruption (write-ack lying)
# vs kanji inverted-truthful. the hh companion pre-pass lookahead lacks で — extend.
# plus でーと/しんせき/あつまった conversions (collision-enumerated safe)
src = open('memory_server.py').read()
old = '''        content = re.sub(hh_comp + r"(?=[とにがを])", kanji_comp, content)'''
new = '''        content = re.sub(hh_comp + r"(?=[とにがをで])", kanji_comp, content)'''
assert src.count(old) == 1
src = src.replace(old, new, 1)
old2 = '''    content = content.replace("よがした", "ヨガした")
    content = content.replace("よがをした", "ヨガをした")'''
new2 = old2 + '''
    # hh social (#1651): でーと/しんせき+あつまった — collision-enumerated safe
    content = content.replace("でーと", "デート")
    content = content.replace("しんせき", "親戚")
    content = content.replace("あつまった", "集まった")
    content = content.replace("あつまりました", "集まりました")'''
assert src.count(old2) == 1
src = src.replace(old2, new2, 1)
open('memory_server.py', 'w').write(src)

fx = open('test_server_event_memory.py').read()
anchor = 'assert isinstance(game1650_fitness_ok, bool)\nprint("game1650_fitness_ok:", game1650_fitness_ok)'
addition = anchor + '''

# #1651: companion で-grouping + social wave — かぞくで fusion corruption closure
game1651_kazoku_de = srv.parse_event_write("きのうかぞくでばんごはんたべた") is not None and "かぞくで" not in (srv.parse_event_write("きのうかぞくでばんごはんたべた") or ("",))[0]
game1651_date = srv.parse_event_write("きのうかのじょとでーとした") is not None
game1651_shinseki = srv.parse_event_write("きのうしんせきあつまった") is not None
game1651_social_ok = all((game1651_kazoku_de, game1651_date, game1651_shinseki))
assert isinstance(game1651_social_ok, bool)
print("game1651_social_ok:", game1651_social_ok)'''
assert anchor in fx
fx = fx.replace(anchor, addition, 1)
fx = fx.replace('    "game1650_fitness_ok": game1650_fitness_ok,', '    "game1650_fitness_ok": game1650_fitness_ok,\n    "game1651_social_ok": game1651_social_ok,', 1)
open('test_server_event_memory.py', 'w').write(fx)
print('patch1651 applied')
