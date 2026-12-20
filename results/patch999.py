from pathlib import Path

path = Path("test_server_event_memory.py")
text = path.read_text(encoding="utf-8")
old = '''print("game998_polite_future_movement_query_ok:", game998_ok)

print("game761_ok:", game761_ok)
'''
new = '''print("game998_polite_future_movement_query_ok:", game998_ok)


# #999: negative polite terminal か — negative polite morphology and cross-register matching
# already existed, but `見ませんでしたか` without ？ never entered the negative query branch
negative_polite_parse_ok = all((
    srv.parse_negative_casual_event_query("英字新聞を読みませんでしたか") == ("英字新聞", "昨日英字新聞を読みませんでした", False),
    srv.parse_negative_casual_event_query("昨日英字新聞を読みませんでしたか") == ("英字新聞", "昨日英字新聞を読みませんでした", True),
    srv.parse_experience_casual_query("英字新聞を読みませんでしたか") == "英字新聞",
))
post("昨日英字新聞を読まなかった")
game999_cross_polite = post("英字新聞を読みませんでしたか")
game999_timed_polite = post("昨日英字新聞を読みませんでしたか")
game999_wrong_verb = post("英字新聞を聞きませんでしたか")
post("昨日木彫人形を作りませんでした")
game999_inverse_casual = post("木彫人形を作らなかった？")
game999_exact_polite = post("木彫人形を作りませんでしたか")
game999_ok = (
    negative_polite_parse_ok
    and game999_cross_polite == "昨日英字新聞を読まなかった。"
    and game999_timed_polite == "昨日英字新聞を読まなかった。"
    and "英字新聞" not in game999_wrong_verb
    and game999_inverse_casual == "昨日木彫人形を作りませんでした。"
    and game999_exact_polite == "昨日木彫人形を作りませんでした。"
)
print("game999_negative_polite_query_ok:", game999_ok)

print("game761_ok:", game761_ok)
'''
if old not in text:
    raise SystemExit("fixture insertion anchor not found")
text = text.replace(old, new, 1)
old = '''    "game998_polite_future_movement_query_ok": game998_ok,
'''
new = '''    "game998_polite_future_movement_query_ok": game998_ok,
    "game999_negative_polite_query_ok": game999_ok,
'''
if old not in text:
    raise SystemExit("result insertion anchor not found")
text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8")
