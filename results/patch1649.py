# #1649: residuals — にく/ふく noun pre-pass (に-initial particle collision) +
# 勝った reverse-context conversion (にかった/がかった — 買った never takes those
# particles directly before the verb, so the conversion is unambiguous)
src = open('memory_server.py').read()
old = '''    content = content.replace("きった", "切った")
    content = content.replace("きりました", "切りました")'''
new = old + '''
    # #1649 residuals: にく starts with the particle に (extraction collision),
    # ふく missing from orthography. 勝った reverse-context: に/が+かった is never
    # 買った — unambiguous in the other direction
    # (?![いく]) guard: 食べにくい/にくらしい adjectival -nikui forms must not convert
    content = re.sub(r"にく(?![いく])", "肉", content)
    content = content.replace("ふく", "服")
    content = content.replace("にかった", "に勝った")
    content = content.replace("がかった", "が勝った")'''
assert src.count(old) == 1
src = src.replace(old, new, 1)
open('memory_server.py', 'w').write(src)

fx = open('test_server_event_memory.py').read()
anchor = 'assert isinstance(game1648_cooking_ok, bool)\nprint("game1648_cooking_ok:", game1648_cooking_ok)'
addition = anchor + '''

# #1649: residuals — にく/ふく nouns + 勝った reverse-context
game1649_niku = srv.parse_event_write("きのうにくやいた") == ("肉", "昨日肉を焼いた")
game1649_fuku = srv.parse_event_write("きのうふくかった") is not None
game1649_katsu = srv.parse_event_write("きのうしあいにかった") is not None
game1649_residual_ok = all((game1649_niku, game1649_fuku, game1649_katsu))
assert isinstance(game1649_residual_ok, bool)
print("game1649_residual_ok:", game1649_residual_ok)'''
assert anchor in fx
fx = fx.replace(anchor, addition, 1)
fx = fx.replace('    "game1648_cooking_ok": game1648_cooking_ok,', '    "game1648_cooking_ok": game1648_cooking_ok,\n    "game1649_residual_ok": game1649_residual_ok,', 1)
open('test_server_event_memory.py', 'w').write(fx)
print('patch1649 applied')
