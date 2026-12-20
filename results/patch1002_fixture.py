from pathlib import Path
path = Path('test_server_event_memory.py')
text = path.read_text()
for old, new in (
    ('    srv.parse_future_yesno_plan_query("9月14日羊毛布を編みますか") is None,', '    srv.parse_future_yesno_plan_query("9月14日羊毛布を編みますか") == ("9月14日", "羊毛布", "編みます"),'),
    ('    srv.parse_future_yesno_plan_query("9月15日羊毛布を編みますか") is None,', '    srv.parse_future_yesno_plan_query("9月15日羊毛布を編みますか") == ("9月15日", "羊毛布", "編みます"),'),
):
    assert text.count(old) == 1, old
    text = text.replace(old, new)
old = '''print("game1001_suru_polite_future_ok:", game1001_ok)

print("game761_ok:", game761_ok)
'''
new = '''print("game1001_suru_polite_future_ok:", game1001_ok)


# #1002: unlexiconed non-shi polite future — the same exact candidate-surface rule
# covers regular godan/ichidan verbs (`編みます`→`編む`, `比べます`→`比べる`)
# without stem collapse into compounds (`編み直す`)
general_future_parse_ok = all((
    srv.parse_future_yesno_plan_query("9月16日葛布を編みますか") == ("9月16日", "葛布", "編みます"),
    srv.parse_future_yesno_plan_query("9月16日柘植板を彫りますか") == ("9月16日", "柘植板", "彫ります"),
    srv.parse_future_yesno_plan_query("9月16日野草茶を比べますか") == ("9月16日", "野草茶", "比べます"),
    srv.parse_future_yesno_plan_query("9月16日しますか") is None,
))
post("9月16日葛布を編む")
game1002_godan_cross = post("9月16日葛布を編みますか")
game1002_compound_guard = post("9月16日葛布を編み直しますか")
post("9月16日葛布を編み直す")
game1002_compound_exact = post("9月16日葛布を編み直しますか")
post("9月16日柘植板を彫ります")
game1002_exact_polite = post("9月16日柘植板を彫りますか")
game1002_inverse_casual = post("9月16日柘植板を彫る？")
post("9月16日野草茶を比べる")
game1002_ichidan_cross = post("9月16日野草茶を比べますか")
game1002_wrong_action = post("9月16日野草茶を織りますか")
game1002_ok = (
    general_future_parse_ok
    and game1002_godan_cross == "はい。9月16日葛布を編む予定。"
    and game1002_compound_guard == "その予定は覚えていません。"
    and game1002_compound_exact == "はい。9月16日葛布を編み直す予定。"
    and game1002_exact_polite == "はい。9月16日柘植板を彫ります。"
    and game1002_inverse_casual == "はい。9月16日柘植板を彫ります。"
    and game1002_ichidan_cross == "はい。9月16日野草茶を比べる予定。"
    and game1002_wrong_action == "その予定は覚えていません。"
)
print("game1002_general_polite_future_ok:", game1002_ok)

print("game761_ok:", game761_ok)
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''    "game1001_suru_polite_future_ok": game1001_ok,
'''
new = '''    "game1001_suru_polite_future_ok": game1001_ok,
    "game1002_general_polite_future_ok": game1002_ok,
'''
assert text.count(old) == 1
text = text.replace(old, new)
path.write_text(text)
print('patched')
