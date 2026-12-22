# #1663: adjective lexicon extension — `きのううるさかった` fused into junk topic `きのう`
# (write-ack lying); はずかしかった/めずらしい uniform honest-None. all three are common
# emotional/state adjectives. both regex copies + hh conversion table stay in sync
src = open('memory_server.py').read()
# 1. frame regexes (2 copies, identical lexicon)
old_lex = '眠かった|眠い|忙しすぎた'
new_lex = '眠かった|眠い|恥ずかしかった|恥ずかしい|珍しかった|珍しい|うるさかった|うるさい|忙しすぎた'
count = src.count(old_lex)
assert count == 2, count
src = src.replace(old_lex, new_lex)
# 2. hh conversion entries
old_hira = '''        ("おいしい", "美味しい"), ("ねむい", "眠い"), ("こわい", "怖い"), ("さむい", "寒い"),
    ):'''
new_hira = '''        ("おいしい", "美味しい"), ("ねむい", "眠い"), ("こわい", "怖い"), ("さむい", "寒い"),
        ("はずかしかった", "恥ずかしかった"), ("めずらしかった", "珍しかった"), ("うるさかった", "うるさかった"),
        ("はずかしい", "恥ずかしい"), ("めずらしい", "珍しい"), ("うるさい", "うるさい"),
    ):'''
assert src.count(old_hira) == 1
src = src.replace(old_hira, new_hira, 1)
open('memory_server.py','w').write(src)

fx = open('test_server_event_memory.py').read()
anchor2 = 'assert isinstance(game1662_pain_wave_ok, bool)\nprint("game1662_pain_wave_ok:", game1662_pain_wave_ok)'
addition2 = anchor2 + '''

# #1663: adjective lexicon extension
game1663_urusai = srv.parse_event_write("きのううるさかった") is not None and srv.parse_event_write("きのううるさかった")[0] != "きのう"
game1663_hazukashii = srv.parse_event_write("昨日恥ずかしかった") is not None
game1663_hh_hazu = srv.parse_event_write("きのうはずかしかった") is not None
game1663_mezurashii = srv.parse_event_write("昨日珍しかった") is not None
game1663_adj_ext_ok = all((game1663_urusai, game1663_hazukashii, game1663_hh_hazu, game1663_mezurashii))
assert isinstance(game1663_adj_ext_ok, bool)
print("game1663_adj_ext_ok:", game1663_adj_ext_ok)'''
assert anchor2 in fx
fx = fx.replace(anchor2, addition2, 1)
fx = fx.replace('    "game1662_pain_wave_ok": game1662_pain_wave_ok,', '    "game1662_pain_wave_ok": game1662_pain_wave_ok,\n    "game1663_adj_ext_ok": game1663_adj_ext_ok,', 1)
open('test_server_event_memory.py','w').write(fx)
print('patch1663 applied')
