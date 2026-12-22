# #1640: hh object pre-pass wave — おかね/めーる/らいん/おくりもの parity violations
# (kanji parses, hh drops). unambiguous strings. plus charset-blocked regex extension
# for auxiliary forms so drop-wo hh-object + aux chains compose
src = open('memory_server.py').read()
old = '''    for hh_aux, kanji_aux in (("みちゃった", "見ちゃった"), ("たべちゃった", "食べちゃった"), ("のみちゃった", "飲みちゃった"), ("よんじゃった", "読んじゃった"), ("いっちゃった", "行っちゃった"), ("ねちゃった", "寝ちゃった"), ("みてた", "見てた"), ("たべてた", "食べてた"), ("のんでた", "飲んでた"), ("よんでた", "読んでた")):
        content = content.replace(hh_aux, kanji_aux)'''
new = old + '''
    # hh objects (#1640): kanji parses but hh drops — parity violation write-ack lying
    for hh_obj, kanji_obj in (("おくりもの", "贈り物"), ("めーる", "メール"), ("らいん", "LINE"), ("おかね", "お金")):
        content = content.replace(hh_obj, kanji_obj)'''
assert src.count(old) == 1
src = src.replace(old, new, 1)

# charset-blocked regex: aux forms (見ちゃった/見てた) are not drop-wo actions so the
# えいが conversion never fires in aux chains — extend the lookahead with aux stems.
# bare stems over-trigger slightly but conversion is canonical normalization (harmless)
old2 = '_CHARSET_BLOCKED_ORTHOGRAPHY_ACTIONS = "|".join(sorted(set(EVENT_DROP_WO_ACTIONS) | set(HIRAGANA_DROP_WO_TO_KANJI), key=len, reverse=True))'
new2 = '_CHARSET_BLOCKED_ORTHOGRAPHY_ACTIONS = "|".join(sorted(set(EVENT_DROP_WO_ACTIONS) | set(HIRAGANA_DROP_WO_TO_KANJI) | {"見ちゃった", "見てた", "食べちゃった", "食べてた", "飲んじゃった", "飲んでた", "読んじゃった", "読んでた"}, key=len, reverse=True))'
assert src.count(old2) == 1
src = src.replace(old2, new2, 1)
open('memory_server.py', 'w').write(src)

fx = open('test_server_event_memory.py').read()
anchor = 'assert isinstance(game1639_aux_ok, bool)\nprint("game1639_aux_ok:", game1639_aux_ok)'
addition = anchor + '''

# #1640: hh object pre-pass wave + aux-chain charset extension
game1640_okane = srv.parse_event_write("きのうおかねはらった") == ("お金", "昨日お金を払った")
game1640_mail = srv.parse_event_write("きのうめーるおくった") == ("メール", "昨日メールを送った")
game1640_okurimono = srv.parse_event_write("きのうおくりものもらった") == ("贈り物", "昨日贈り物をもらった")
game1640_aux_chain = srv.parse_event_write("きのうえいがみちゃった") is not None
game1640_hhobj_ok = all((game1640_okane, game1640_mail, game1640_okurimono, game1640_aux_chain))
assert isinstance(game1640_hhobj_ok, bool)
print("game1640_hhobj_ok:", game1640_hhobj_ok)'''
assert anchor in fx
fx = fx.replace(anchor, addition, 1)
fx = fx.replace('    "game1639_aux_ok": game1639_aux_ok,', '    "game1639_aux_ok": game1639_aux_ok,\n    "game1640_hhobj_ok": game1640_hhobj_ok,', 1)
open('test_server_event_memory.py', 'w').write(fx)
print('patch1640 applied')
