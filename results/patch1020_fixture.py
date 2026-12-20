from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1019 te-ki negative/future scope。negative は exact compound claim として保存し、
'''
entry='''#1020 intransitive manner te-ki negative/future。`泳いでこなかった` は
# plain `泳がなかった` を意味しない exact compound negative として保存し、
# bare compound negative の suru/drop-wo steal corruption は honest fallback に止める。
import copy as _copy1020
game1020_saved_index = _copy1020.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
fallback1020 = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
post("昨日泳いでこなかった")
game1020_negative_exact = post("昨日泳いでこなかった？")
game1020_negative_polite = post("昨日泳いできませんでしたか？")
game1020_negative_base_negative = post("昨日泳がなかった？")
game1020_negative_base_positive = post("昨日泳いだ？")
game1020_negative_wrong_time = post("一昨日泳いでこなかった？")
game1020_correction_ack = post("いや、泳いだ")
game1020_correction_query = post("昨日泳いだ？")
game1020_correction_state = srv.experience_index.get("泳ぎ") == ["昨日泳いだ"]
srv.experience_index.clear()
post("昨日走ってきませんでした")
game1020_run_exact = post("昨日走ってきませんでしたか？")
game1020_run_casual = post("昨日走ってこなかった？")
game1020_run_base_negative = post("昨日走らなかった？")
game1020_run_base_positive = post("昨日走った？")
srv.experience_index.clear()
post("昨日歩いた")
post("昨日歩いてこなかった")
game1020_coexist_state = srv.experience_index.get("歩き") == ["昨日歩いた", "昨日歩いてこなかった"]
game1020_coexist_positive_query = post("昨日歩いた？")
game1020_coexist_negative_query = post("昨日歩いてこなかった？")
srv.experience_index.clear()
post("明日泳いでくる")
game1020_future_exact = post("明日泳いでくる？")
game1020_future_polite = post("明日泳いできますか？")
game1020_future_base = post("明日泳ぐ？")
game1020_future_wrong_time = post("来週泳いでくる？")
game1020_cancel_ack = post("やっぱり明日泳いでくるのやめた")
game1020_cancel_query = post("明日泳いでくる？")
game1020_cancel_state = srv.experience_index.get("泳ぎ") is None
game1020_cancel_repeat = post("やっぱり明日泳いでくるのやめた")
srv.experience_index.clear()
post("明日走ってきます")
game1020_future_run_exact = post("明日走ってきますか？")
game1020_future_run_casual = post("明日走ってくる？")
game1020_future_run_base = post("明日走る？")
srv.experience_index.clear()
game1020_unsupported_negative = post("昨日読んできませんでした")
game1020_unsupported_state = not srv.experience_index.get("読") and not srv.experience_index.get("きませんで")
game1020_parse_ok = all((
    srv.parse_negative_event_write("昨日泳いでこなかった") == ("泳ぎ", "昨日泳いでこなかった"),
    srv.parse_negative_event_write("昨日泳いできませんでした") == ("泳ぎ", "昨日泳いできませんでした"),
    srv.parse_negative_event_write("昨日読んできませんでした") is None,
    srv.parse_event_write("明日泳いでくる") == ("泳ぎ", "明日泳いでくる予定"),
    srv.parse_event_write("明日走ってきます") == ("走り", "明日走ってきます"),
    "泳いでくる" in srv.polite_future_casual_forms("泳いできます"),
    srv.correction_action_matches("泳いだ", "泳いでこなかった"),
    not srv.casual_positive_query_event_match("泳ぎ", "昨日泳いだ", "昨日泳いでこなかった", True),
))
srv.experience_index.clear()
srv.experience_index.update(game1020_saved_index)
game1020_ok = (
    game1020_parse_ok
    and game1020_correction_state
    and game1020_coexist_state
    and game1020_cancel_state
    and game1020_unsupported_state
    and game1020_negative_exact == "昨日泳いでこなかった。"
    and game1020_negative_polite == "昨日泳いでこなかった。"
    and game1020_negative_base_negative == fallback1020
    and game1020_negative_base_positive == fallback1020
    and game1020_negative_wrong_time == fallback1020
    and game1020_correction_ack == "はい。"
    and game1020_correction_query == "昨日泳いだ。"
    and game1020_run_exact == "昨日走ってきませんでした。"
    and game1020_run_casual == "昨日走ってきませんでした。"
    and game1020_run_base_negative == fallback1020
    and game1020_run_base_positive == fallback1020
    and game1020_coexist_positive_query == "昨日歩いた。"
    and game1020_coexist_negative_query == "昨日歩いた\\n昨日歩いてこなかった。"
    and game1020_future_exact == "はい。明日泳いでくる予定。"
    and game1020_future_polite == "はい。明日泳いでくる予定。"
    and game1020_future_base == "その予定は覚えていません。"
    and game1020_future_wrong_time == "その予定は覚えていません。"
    and game1020_cancel_ack == "はい。"
    and game1020_cancel_query == "その予定は覚えていません。"
    and game1020_cancel_repeat == fallback1020
    and game1020_future_run_exact == "はい。明日走ってきます。"
    and game1020_future_run_casual == "はい。明日走ってきます。"
    and game1020_future_run_base == "その予定は覚えていません。"
    and game1020_unsupported_negative == fallback1020
)
print("game1020_manner_teki_scope_ok:", game1020_ok)

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
old='''    "game1019_teki_negative_future_ok": game1019_ok,
'''
new='''    "game1020_manner_teki_scope_ok": game1020_ok,
    "game1019_teki_negative_future_ok": game1019_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture patched')
