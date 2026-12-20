from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''print("game1018_godan_teki_polite_ok:", game1018_ok)

print("game761_ok:", game761_ok)
'''
insert='''print("game1018_godan_teki_polite_ok:", game1018_ok)

#1019 te-ki negative/future scope。negative は exact compound claim として保存し、
# plain positive/negative へ意味を広げない。future は exact errand plan として closure。
# 保存瓶/漢和辞典/伝票/雑穀米/昆虫図鑑は insertion 前 grep 0。
fallback1019 = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
post("昨日保存瓶買ってきませんでした")
game1019_negative_exact = post("昨日保存瓶買ってきませんでしたか？")
game1019_negative_casual = post("昨日保存瓶買ってこなかった？")
game1019_negative_timeless = post("保存瓶買ってこなかった？")
game1019_negative_wrong_time = post("一昨日保存瓶買ってこなかった？")
game1019_negative_base_negative = post("昨日保存瓶買わなかった？")
game1019_negative_base_positive = post("昨日保存瓶買った？")
game1019_correction_ack = post("いや、買った")
game1019_correction_query = post("昨日保存瓶買った？")
game1019_correction_state = srv.experience_index.get("保存瓶") == ["昨日保存瓶を買った"]
post("昨日漢和辞典読んできませんでした")
game1019_yonde_exact = post("昨日漢和辞典読んできませんでしたか？")
game1019_yonde_casual = post("昨日漢和辞典読んでこなかった？")
game1019_yonde_base_negative = post("昨日漢和辞典読まなかった？")
game1019_yonde_base_positive = post("昨日漢和辞典読んだ？")
post("昨日伝票書いた")
game1019_coexist_positive_before = srv.experience_index.get("伝票") == ["昨日伝票を書いた"]
post("昨日伝票書いてこなかった")
game1019_coexist_state = srv.experience_index.get("伝票") == ["昨日伝票を書いた", "昨日伝票を書いてこなかった"]
game1019_coexist_positive_query = post("昨日伝票書いた？")
game1019_coexist_negative_query = post("昨日伝票書いてこなかった？")
game1019_coexist_base_negative = post("昨日伝票書かなかった？")
post("明日雑穀米買ってきます")
game1019_future_exact = post("明日雑穀米買ってきますか？")
game1019_future_casual = post("明日雑穀米買ってくる？")
game1019_future_timeless = post("雑穀米買ってくる？")
game1019_future_wrong_time = post("来週雑穀米買ってくる？")
game1019_future_base_polite = post("明日雑穀米買いますか？")
game1019_future_base_casual = post("明日雑穀米買う？")
post("明日昆虫図鑑読んでくる")
game1019_future_yonde_exact = post("明日昆虫図鑑読んできますか？")
game1019_future_yonde_casual = post("明日昆虫図鑑読んでくる？")
game1019_cancel_ack = post("やっぱり明日昆虫図鑑読んでくるのやめた")
game1019_cancel_query = post("明日昆虫図鑑読んでくる？")
game1019_cancel_state = srv.experience_index.get("昆虫図鑑") is None
game1019_cancel_repeat = post("やっぱり明日昆虫図鑑読んでくるのやめた")
game1019_parse_ok = all((
    srv.parse_negative_event_write("昨日保存瓶買ってきませんでした") == ("保存瓶", "昨日保存瓶を買ってきませんでした"),
    srv.parse_negative_event_write("昨日保存瓶買ってこなかった") == ("保存瓶", "昨日保存瓶を買ってこなかった"),
    srv.parse_negative_event_write("昨日漢和辞典読んできませんでした") == ("漢和辞典", "昨日漢和辞典を読んできませんでした"),
    srv.parse_event_write("明日雑穀米買ってきます") == ("雑穀米", "明日雑穀米を買ってきます"),
    srv.parse_event_write("明日雑穀米買ってくる") == ("雑穀米", "明日雑穀米を買ってくる予定"),
    srv.parse_event_write("明日昆虫図鑑読んでくる") == ("昆虫図鑑", "明日昆虫図鑑を読んでくる予定"),
    srv.parse_future_yesno_plan_query("明日昆虫図鑑読んできますか？") == ("明日", "昆虫図鑑", "読んできます"),
    srv.parse_future_yesno_plan_query("明日昆虫図鑑読んでくる？") == ("明日", "昆虫図鑑", "読んでくる"),
    "読んでくる" in srv.polite_future_casual_forms("読んできます"),
    srv.future_object_event_action("昆虫図鑑", "明日昆虫図鑑を読んでくる予定") == "読んでくる予定",
    srv.correction_action_matches("買った", "買ってきませんでした"),
    not srv.casual_positive_query_event_match("保存瓶", "昨日保存瓶を買った", "昨日保存瓶を買ってきませんでした", True),
))
game1019_ok = (
    game1019_parse_ok
    and game1019_correction_state
    and game1019_coexist_positive_before
    and game1019_coexist_state
    and game1019_cancel_state
    and game1019_negative_exact == "昨日保存瓶を買ってきませんでした。"
    and game1019_negative_casual == "昨日保存瓶を買ってきませんでした。"
    and game1019_negative_timeless == "昨日保存瓶を買ってきませんでした。"
    and game1019_negative_wrong_time == fallback1019
    and game1019_negative_base_negative == fallback1019
    and game1019_negative_base_positive == fallback1019
    and game1019_correction_ack == "はい。"
    and game1019_correction_query == "昨日保存瓶を買った。"
    and game1019_yonde_exact == "昨日漢和辞典を読んできませんでした。"
    and game1019_yonde_casual == "昨日漢和辞典を読んできませんでした。"
    and game1019_yonde_base_negative == fallback1019
    and game1019_yonde_base_positive == fallback1019
    and game1019_coexist_positive_query == "昨日伝票を書いた。"
    and game1019_coexist_negative_query == "昨日伝票を書いた\n昨日伝票を書いてこなかった。"
    and game1019_coexist_base_negative == "昨日伝票を書いた。"
    and game1019_future_exact == "はい。明日雑穀米を買ってきます。"
    and game1019_future_casual == "はい。明日雑穀米を買ってきます。"
    and game1019_future_timeless == "はい。明日雑穀米を買ってきます。"
    and game1019_future_wrong_time == "その予定は覚えていません。"
    and game1019_future_base_polite == "その予定は覚えていません。"
    and game1019_future_base_casual == "その予定は覚えていません。"
    and game1019_future_yonde_exact == "はい。明日昆虫図鑑を読んでくる予定。"
    and game1019_future_yonde_casual == "はい。明日昆虫図鑑を読んでくる予定。"
    and game1019_cancel_ack == "はい。"
    and game1019_cancel_query == "その予定は覚えていません。"
    and game1019_cancel_repeat == fallback1019
)
print("game1019_teki_negative_future_ok:", game1019_ok)

print("game761_ok:", game761_ok)
'''
assert s.count(marker)==1
s=s.replace(marker,insert,1)
old='''    "game1018_godan_teki_polite_ok": game1018_ok,
'''
new='''    "game1018_godan_teki_polite_ok": game1018_ok,
    "game1019_teki_negative_future_ok": game1019_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture added')
