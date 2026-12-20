from pathlib import Path
path = Path('test_server_event_memory.py')
text = path.read_text()
old = '''print("game999_negative_polite_query_ok:", game999_ok)

print("game761_ok:", game761_ok)
'''
new = '''print("game999_negative_polite_query_ok:", game999_ok)


# #1000: non-movement polite future — lexicon-validated masu/dictionary pairs cover
# object plans (`羊毛布を作りますか`) and objectless intransitives (`走りますか`) without
# suffix collisions (`思い出す` must not answer `出しますか`)
nonmovement_future_parse_ok = all((
    srv.parse_future_yesno_plan_query("9月14日羊毛布を作りますか") == ("9月14日", "羊毛布", "作ります"),
    srv.parse_future_yesno_plan_query("9月14日走りますか") == ("9月14日", "", "走ります"),
    srv.parse_future_yesno_plan_query("9月14日羊毛布を編みますか") is None,
    srv.parse_future_yesno_plan_query("9月14日確認しますか") is None,
))
post("9月14日羊毛布を作る")
game1000_cross_object = post("9月14日羊毛布を作りますか")
game1000_wrong_object_action = post("9月14日羊毛布を買いますか")
post("9月14日岩塩を買います")
game1000_exact_object = post("9月14日岩塩を買いますか")
game1000_inverse_casual = post("9月14日岩塩を買う？")
post("9月14日走る")
game1000_intrans_cross = post("9月14日走りますか")
game1000_wrong_intrans = post("9月14日泳ぎますか")
post("9月14日形見を思い出す")
game1000_compound_guard = post("9月14日出しますか")
post("9月14日版画紙を出す")
game1000_objectless_exact = post("9月14日出しますか")
game1000_ok = (
    nonmovement_future_parse_ok
    and game1000_cross_object == "はい。9月14日羊毛布を作る予定。"
    and game1000_wrong_object_action == "その予定は覚えていません。"
    and game1000_exact_object == "はい。9月14日岩塩を買います。"
    and game1000_inverse_casual == "はい。9月14日岩塩を買います。"
    and game1000_intrans_cross == "はい。9月14日走る予定。"
    and game1000_wrong_intrans == "その予定は覚えていません。"
    and game1000_compound_guard == "その予定は覚えていません。"
    and game1000_objectless_exact == "はい。9月14日版画紙を出す予定。"
)
print("game1000_nonmovement_polite_future_ok:", game1000_ok)

print("game761_ok:", game761_ok)
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''    "game999_negative_polite_query_ok": game999_ok,
'''
new = '''    "game999_negative_polite_query_ok": game999_ok,
    "game1000_nonmovement_polite_future_ok": game1000_ok,
'''
assert text.count(old) == 1
text = text.replace(old, new)
path.write_text(text)
print('patched')
