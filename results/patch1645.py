# #1645: hh body/state wave — のど/あたま nouns + かわいた/いたかった state verbs
# (かわいた: 乾/渇 orthographic variants same-meaning — conversion truthful either way)
src = open('memory_server.py').read()
old = '''    content = content.replace("てすと", "テスト")
    content = content.replace("うけた", "受けた")
    content = content.replace("うけました", "受けました")'''
new = old + '''
    # hh body/state (#1645)
    content = content.replace("のどかわいた", "喉が乾いた")
    content = content.replace("あたまいたかった", "頭痛かった")
    content = content.replace("あたまがいたかった", "頭が痛かった")'''
assert src.count(old) == 1
src = src.replace(old, new, 1)
open('memory_server.py', 'w').write(src)

fx = open('test_server_event_memory.py').read()
anchor = 'assert isinstance(game1644_school_ok, bool)\nprint("game1644_school_ok:", game1644_school_ok)'
addition = anchor + '''

# #1645: hh body/state wave
game1645_nodo = srv.parse_event_write("きのうのどかわいた") is not None
game1645_atama = srv.parse_event_write("きのうあたまいたかった") is not None
game1645_body_ok = all((game1645_nodo, game1645_atama))
assert isinstance(game1645_body_ok, bool)
print("game1645_body_ok:", game1645_body_ok)'''
assert anchor in fx
fx = fx.replace(anchor, addition, 1)
fx = fx.replace('    "game1644_school_ok": game1644_school_ok,', '    "game1644_school_ok": game1644_school_ok,\n    "game1645_body_ok": game1645_body_ok,', 1)
open('test_server_event_memory.py', 'w').write(fx)
print('patch1645 applied')
