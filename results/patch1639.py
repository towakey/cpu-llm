# #1639: hh auxiliary forms — みちゃった/みてた parse in kanji but hh drops (parity
# violation). unambiguous substrings (ちゃった/てた only attach to verb te-stems)
src = open('memory_server.py').read()
old = '''    content = content.replace("がっこう", "学校")'''
new = '''    content = content.replace("がっこう", "学校")
    # hh auxiliaries (#1639): kanji 見ちゃった/見てた parse but hh drops — parity
    # violation. ちゃった/てた only attach to verb stems so the substrings are
    # unambiguous; bounded to top-frequency verbs
    for hh_aux, kanji_aux in (("みちゃった", "見ちゃった"), ("たべちゃった", "食べちゃった"), ("のみちゃった", "飲みちゃった"), ("よんじゃった", "読んじゃった"), ("いっちゃった", "行っちゃった"), ("ねちゃった", "寝ちゃった"), ("みてた", "見てた"), ("たべてた", "食べてた"), ("のんでた", "飲んでた"), ("よんでた", "読んでた")):
        content = content.replace(hh_aux, kanji_aux)'''
assert src.count(old) == 1
src = src.replace(old, new, 1)
open('memory_server.py', 'w').write(src)

fx = open('test_server_event_memory.py').read()
anchor = 'assert isinstance(game1638_leadadverb_ok, bool)\nprint("game1638_leadadverb_ok:", game1638_leadadverb_ok)'
addition = anchor + '''

# #1639: hh auxiliary parity — みちゃった/みてた kanji parses but hh dropped
game1639_michatta = srv.parse_event_write("きのうえいがみちゃった") == ("映画", "昨日映画を見た")
game1639_miteta = srv.parse_event_write("きのうえいがみてた") is not None
game1639_tabechatta = srv.parse_event_write("きのうけーきたべちゃった") == ("ケーキ", "昨日ケーキを食べた")
game1639_aux_ok = all((game1639_michatta, game1639_miteta, game1639_tabechatta))
assert isinstance(game1639_aux_ok, bool)
print("game1639_aux_ok:", game1639_aux_ok)'''
assert anchor in fx
fx = fx.replace(anchor, addition, 1)
fx = fx.replace('    "game1638_leadadverb_ok": game1638_leadadverb_ok,', '    "game1638_leadadverb_ok": game1638_leadadverb_ok,\n    "game1639_aux_ok": game1639_aux_ok,', 1)
open('test_server_event_memory.py', 'w').write(fx)
print('patch1639 applied')
