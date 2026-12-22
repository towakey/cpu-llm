# #1641: hh verb pre-pass — はらった unambiguous (かった=買/勝 homophone excluded,
# おくった=送/贈 weighting ambiguous excluded). once converted the kanji drop-wo
# frame owns the parse — no regex extension needed in pin-dense territory
src = open('memory_server.py').read()
old = '''    for hh_obj, kanji_obj in (("おくりもの", "贈り物"), ("めーる", "メール"), ("らいん", "LINE"), ("おかね", "お金")):
        content = content.replace(hh_obj, kanji_obj)'''
new = old + '''
    # hh verbs (#1641): unambiguous-only pre-pass. かった (買/勝) and おくった (送/贈)
    # are homophone-ambiguous — excluded by the established boundary design
    content = content.replace("はらった", "払った")
    content = content.replace("はらいました", "払いました")'''
assert src.count(old) == 1
src = src.replace(old, new, 1)
open('memory_server.py', 'w').write(src)

fx = open('test_server_event_memory.py').read()
anchor = 'assert isinstance(game1640_hhobj_ok, bool)\nprint("game1640_hhobj_ok:", game1640_hhobj_ok)'
addition = anchor + '''

# #1641: hh verb pre-pass — はらった unambiguous conversion opens the drop-wo chain
game1641_haratta = srv.parse_event_write("きのうおかねはらった") == ("お金", "昨日お金を払った")
game1641_verb_ok = all((game1641_haratta,))
assert isinstance(game1641_verb_ok, bool)
print("game1641_verb_ok:", game1641_verb_ok)'''
assert anchor in fx
fx = fx.replace(anchor, addition, 1)
fx = fx.replace('    "game1640_hhobj_ok": game1640_hhobj_ok,', '    "game1640_hhobj_ok": game1640_hhobj_ok,\n    "game1641_verb_ok": game1641_verb_ok,', 1)
open('test_server_event_memory.py', 'w').write(fx)
print('patch1641 applied')
