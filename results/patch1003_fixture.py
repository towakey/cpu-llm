from pathlib import Path
path = Path('test_server_event_memory.py')
text = path.read_text()
old = '''print("game1002_general_polite_future_ok:", game1002_ok)

print("game761_ok:", game761_ok)
'''
new = '''print("game1002_general_polite_future_ok:", game1002_ok)


# #1003: exact casual inverse future — dictionary-form queries derive candidate polite
# surfaces and compare exact actions, so `彫る？` no longer stem-matches `彫り直します`.
# fused casual queries (`白樺皮編む？`) stay reachable through exact topic+action composite
inverse_future_form_ok = all((
    "彫ります" in srv.casual_future_polite_forms("彫る"),
    "編みます" in srv.casual_future_polite_forms("編む"),
    srv.casual_future_polite_forms("行ってくる") == ("行ってきます",),
    srv.casual_future_polite_forms("なさる") == ("なさいます",),
))
post("9月17日琥珀板を彫り直します")
game1003_compound_guard = post("9月17日琥珀板を彫る？")
game1003_compound_exact = post("9月17日琥珀板を彫り直す？")
post("9月17日藍染布を編みます")
game1003_polite_inverse = post("9月17日藍染布を編む？")
game1003_wrong_compound = post("9月17日藍染布を編み直す？")
post("9月17日紫草根を比べる")
game1003_casual_exact = post("9月17日紫草根を比べる？")
post("9月17日金継工房に行ってきます")
game1003_roundtrip_inverse = post("9月17日金継工房に行ってくる？")
game1003_movement_base_guard = post("9月17日金継工房に行く？")
game1003_fused_roundtrip = post("9月17日金継工房行ってくる？")
post("9月17日白樺皮を編む")
game1003_fused_wodrop = post("9月17日白樺皮編む？")
game1003_ok = (
    inverse_future_form_ok
    and game1003_compound_guard == "その予定は覚えていません。"
    and game1003_compound_exact == "はい。9月17日琥珀板を彫り直します。"
    and game1003_polite_inverse == "はい。9月17日藍染布を編みます。"
    and game1003_wrong_compound == "その予定は覚えていません。"
    and game1003_casual_exact == "はい。9月17日紫草根を比べる予定。"
    and game1003_roundtrip_inverse == "はい。9月17日金継工房に行ってきます。"
    and game1003_movement_base_guard == "その予定は覚えていません。"
    and game1003_fused_roundtrip == "はい。9月17日金継工房に行ってきます。"
    and game1003_fused_wodrop == "はい。9月17日白樺皮を編む予定。"
)
print("game1003_exact_casual_inverse_future_ok:", game1003_ok)

print("game761_ok:", game761_ok)
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''    "game1002_general_polite_future_ok": game1002_ok,
'''
new = '''    "game1002_general_polite_future_ok": game1002_ok,
    "game1003_exact_casual_inverse_future_ok": game1003_ok,
'''
assert text.count(old) == 1
text = text.replace(old, new)
path.write_text(text)
print('patched')
