from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''print("game1016_transport_kanji_kuru_ok:", game1016_ok)

print("game761_ok:", game761_ok)
'''
insert='''print("game1016_transport_kanji_kuru_ok:", game1016_ok)

#1017 object ばかり fusion。positive は弱い event canonical、negative は意味が変わるため reject。
# 干物/蒸留酒/焙煎豆/化石/標本/星座図/古地図/鉱石は insertion 前 grep 0。
fallback1017 = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
post("昨日干物ばかり食べた")
game1017_positive_exact = post("昨日干物ばかり食べた？")
game1017_positive_base = post("昨日干物食べた？")
game1017_positive_timeless = post("干物ばかり食べた？")
post("昨日蒸留酒ばっかり飲んだ")
game1017_bakkari_exact = post("昨日蒸留酒ばっかり飲んだ？")
game1017_bakkari_base = post("昨日蒸留酒飲んだ？")
post("昨日焙煎豆ばっか買った")
game1017_bakka_exact = post("昨日焙煎豆ばっか買った？")
game1017_bakka_base = post("昨日焙煎豆買った？")
post("昨日化石ばかり見ました")
game1017_polite_exact = post("昨日化石ばかり見ましたか？")
game1017_polite_base = post("昨日化石見ましたか？")
game1017_polite_casual = post("昨日化石見た？")
game1017_negative_write = post("昨日標本ばかり見なかった")
game1017_negative_state = srv.experience_index.get("標本") is None and srv.experience_index.get("標本ばかり") is None
post("明日星座図ばかり見る")
game1017_future_exact = post("明日星座図ばかり見る？")
game1017_future_base = post("明日星座図見る？")
game1017_future_timeless = post("星座図ばかり見る？")
post("明日古地図ばっかり見ます")
game1017_future_polite_exact = post("明日古地図ばっかり見ますか？")
game1017_future_polite_base = post("明日古地図見ますか？")
game1017_future_polite_casual = post("明日古地図見る？")
game1017_cancel_ack = post("やっぱり明日星座図ばかり見るのやめた")
game1017_cancel_query = post("明日星座図見る？")
game1017_cancel_state = srv.experience_index.get("星座図") is None
game1017_cancel_repeat = post("やっぱり明日星座図ばかり見るのやめた")
post("昨日鉱石3個ばかり買った")
game1017_quantity_exact = post("昨日鉱石買った？")
game1017_quantity_canonical = srv.experience_index.get("鉱石") == ["昨日鉱石を3個買った"]
game1017_correction_ack = post("いや、食べなかった")
game1017_correction_query = post("昨日干物食べなかった？")
game1017_correction_state = srv.experience_index.get("干物") == ["昨日干物を食べなかった"]
game1017_parse_ok = all((
    srv.parse_event_write("昨日干物ばかり食べた") == ("干物", "昨日干物を食べた"),
    srv.parse_event_write("昨日化石ばかり見ました") == ("化石", "昨日化石を見ました"),
    srv.parse_event_write("明日星座図ばかり見る") == ("星座図", "明日星座図を見る予定"),
    srv.parse_event_write("昨日標本ばかり見なかった") is None,
    srv.parse_future_yesno_plan_query("明日星座図ばかり見る？") == ("明日", "星座図", "見る"),
    srv.parse_future_yesno_plan_query("明日古地図ばっかり見ますか？") == ("明日", "古地図", "見ます"),
))
game1017_ok = (
    game1017_parse_ok
    and game1017_negative_state
    and game1017_cancel_state
    and game1017_quantity_canonical
    and game1017_correction_state
    and game1017_positive_exact == "昨日干物を食べた。"
    and game1017_positive_base == "昨日干物を食べた。"
    and game1017_positive_timeless == "昨日干物を食べた。"
    and game1017_bakkari_exact == "昨日蒸留酒を飲んだ。"
    and game1017_bakkari_base == "昨日蒸留酒を飲んだ。"
    and game1017_bakka_exact == "昨日焙煎豆を買った。"
    and game1017_bakka_base == "昨日焙煎豆を買った。"
    and game1017_polite_exact == "昨日化石を見ました。"
    and game1017_polite_base == "昨日化石を見ました。"
    and game1017_polite_casual == "昨日化石を見ました。"
    and game1017_negative_write == fallback1017
    and game1017_future_exact == "はい。明日星座図を見る予定。"
    and game1017_future_base == "はい。明日星座図を見る予定。"
    and game1017_future_timeless == "はい。明日星座図を見る予定。"
    and game1017_future_polite_exact == "はい。明日古地図を見ます。"
    and game1017_future_polite_base == "はい。明日古地図を見ます。"
    and game1017_future_polite_casual == "はい。明日古地図を見ます。"
    and game1017_cancel_ack == "はい。"
    and game1017_cancel_query == "その予定は覚えていません。"
    and game1017_cancel_repeat == fallback1017
    and game1017_quantity_exact == "昨日鉱石を3個買った。"
    and game1017_correction_ack == "はい。"
    and game1017_correction_query == "昨日干物を食べなかった。"
)
print("game1017_bakari_object_ok:", game1017_ok)

print("game761_ok:", game761_ok)
'''
assert s.count(marker)==1
s=s.replace(marker,insert,1)
old='''    "game1016_transport_kanji_kuru_ok": game1016_ok,
'''
new='''    "game1016_transport_kanji_kuru_ok": game1016_ok,
    "game1017_bakari_object_ok": game1017_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture added')
