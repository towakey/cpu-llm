from pathlib import Path
path = Path('test_server_event_memory.py')
text = path.read_text()
old = '''print("game1004_copula_existence_query_ok:", game1004_ok)

print("game761_ok:", game761_ok)
'''
new = '''print("game1004_copula_existence_query_ok:", game1004_ok)


# #1005: strict-future/past-tense mismatch guard — `明日飲んだ？` is incoherent as an
# episodic query; generic topic extraction must not bypass the structured parse rejection
# and enumerate a same-topic memory whose stored date contradicts the asked time
fallback1005 = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
post("昨日焙じ茶を飲んだ")
post("昨日干し柿を食べなかった")
game1005_mismatch_positive = post("明日焙じ茶を飲んだ？")
game1005_mismatch_wodrop = post("明日焙じ茶飲んだ？")
game1005_mismatch_polite = post("明日焙じ茶を飲みましたか？")
game1005_mismatch_recall = post("明日焙じ茶を飲んだっけ？")
game1005_mismatch_negative = post("明日干し柿を食べなかった？")
game1005_valid_positive = post("昨日焙じ茶を飲んだ？")
game1005_valid_negative = post("昨日干し柿を食べなかった？")
game1005_helper_ok = all((
    srv.future_time_past_tense_query("明日焙じ茶を飲んだ？"),
    srv.future_time_past_tense_query("明日焙じ茶を飲みましたか？"),
    srv.future_time_past_tense_query("明日焙じ茶を飲んだっけ？"),
    srv.future_time_past_tense_query("明日焙じ茶を飲んだかな？"),
    srv.future_time_past_tense_query("明日焙じ茶を読んだ？"),
    srv.future_time_past_tense_query("明日焙じ茶を泳いだ？"),
    not srv.future_time_past_tense_query("明日焙じ茶を飲む？"),
    not srv.future_time_past_tense_query("今日焙じ茶を飲んだ？"),
    not srv.future_time_past_tense_query("金曜日に焙じ茶を飲んだ？"),
    not srv.future_time_past_tense_query("昨日焙じ茶を飲んだ？"),
))
game1005_ok = (
    game1005_helper_ok
    and game1005_mismatch_positive == fallback1005
    and game1005_mismatch_wodrop == fallback1005
    and game1005_mismatch_polite == fallback1005
    and game1005_mismatch_recall == fallback1005
    and game1005_mismatch_negative == fallback1005
    and game1005_valid_positive == "昨日焙じ茶を飲んだ。"
    and game1005_valid_negative == "昨日干し柿を食べなかった。"
)
print("game1005_future_past_mismatch_guard_ok:", game1005_ok)

print("game761_ok:", game761_ok)
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''    "game1004_copula_existence_query_ok": game1004_ok,
'''
new = '''    "game1004_copula_existence_query_ok": game1004_ok,
    "game1005_future_past_mismatch_guard_ok": game1005_ok,
'''
assert text.count(old) == 1
text = text.replace(old, new)
path.write_text(text)
print('patched')
