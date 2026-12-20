from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''print("game1012_roundtrip_transport_cancel_ok:", game1012_ok)

print("game761_ok:", game761_ok)
'''
insert='''print("game1012_roundtrip_transport_cancel_ok:", game1012_ok)

#1013 wo-drop/fused transport。連れて行く/行ってくる/base 連れる。
# 養子/弟子/老人/病人/子猫/子犬/幼猫/老猫/後輩/娘/仔猫は insertion 前 grep 0。
fallback1013 = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
post("昨日養子連れて行った")
game1013_positive_exact = post("昨日養子連れて行った？")
game1013_positive_timeless = post("養子連れて行った？")
game1013_positive_polite_query = post("昨日養子を連れて行きましたか？")
game1013_positive_wrong_time = post("一昨日養子連れて行った？")
game1013_positive_negative_contradiction = post("昨日養子連れて行かなかった？")
post("昨日弟子連れて行きました")
game1013_polite_positive_exact = post("昨日弟子連れて行きましたか？")
game1013_polite_positive_casual = post("昨日弟子連れて行った？")
game1013_polite_positive_timeless = post("弟子連れて行った？")
post("昨日老人連れて行かなかった")
game1013_negative_exact = post("昨日老人連れて行かなかった？")
game1013_negative_timeless = post("老人連れて行かなかった？")
game1013_negative_polite_query = post("昨日老人連れて行きませんでしたか？")
game1013_negative_wrong_time = post("一昨日老人連れて行かなかった？")
game1013_negative_base_guard = post("昨日老人連れなかった？")
game1013_negative_positive_contradiction = post("昨日老人連れて行った？")
post("昨日病人連れて行きませんでした")
game1013_polite_negative_exact = post("昨日病人連れて行きませんでしたか？")
game1013_polite_negative_casual = post("昨日病人連れて行かなかった？")
game1013_polite_negative_timeless = post("病人連れて行かなかった？")
post("昨日子猫連れて行ってきた")
game1013_roundtrip_positive_exact = post("昨日子猫連れて行ってきた？")
game1013_roundtrip_positive_timeless = post("子猫連れて行ってきた？")
game1013_roundtrip_positive_polite = post("昨日子猫連れて行ってきましたか？")
game1013_roundtrip_positive_base = post("昨日子猫連れて行った？")
post("昨日子犬連れて行ってこなかった")
game1013_roundtrip_negative_exact = post("昨日子犬連れて行ってこなかった？")
game1013_roundtrip_negative_timeless = post("子犬連れて行ってこなかった？")
game1013_roundtrip_negative_polite = post("昨日子犬連れて行ってきませんでしたか？")
game1013_roundtrip_negative_base_guard = post("昨日子犬連れて行かなかった？")
post("昨日幼猫連れてこなかった")
game1013_kuru_negative_exact = post("昨日幼猫連れてこなかった？")
game1013_kuru_negative_timeless = post("幼猫連れてこなかった？")
game1013_kuru_negative_polite = post("昨日幼猫連れてきませんでしたか？")
game1013_kuru_negative_base_guard = post("昨日幼猫連れなかった？")
post("昨日老猫連れなかった")
game1013_base_negative_exact = post("昨日老猫連れなかった？")
game1013_base_negative_timeless = post("老猫連れなかった？")
game1013_base_negative_polite = post("昨日老猫連れませんでしたか？")
post("昨日後輩連れて行かなかった")
game1013_inverse_positive_ack = post("いや、連れて行った")
game1013_inverse_positive_query = post("昨日後輩連れて行った？")
post("昨日娘連れて行ってきた")
game1013_inverse_negative_ack = post("いや、連れて行ってこなかった")
game1013_inverse_negative_query = post("昨日娘連れて行ってこなかった？")
post("昨日仔猫連れてこなかった")
game1013_kuru_positive_ack = post("いや、連れてきた")
game1013_kuru_positive_query = post("昨日仔猫連れてきた？")
game1013_parse_ok = all((
    srv.parse_event_write("昨日養子連れて行った") == ("養子", "昨日養子を連れて行った"),
    srv.parse_event_write("昨日老人連れて行かなかった") == ("老人", "昨日老人を連れて行かなかった"),
    srv.parse_event_write("昨日子犬連れて行ってこなかった") == ("子犬", "昨日子犬を連れて行ってこなかった"),
    srv.parse_event_write("昨日幼猫連れてこなかった") == ("幼猫", "昨日幼猫を連れてこなかった"),
    srv.parse_negative_casual_event_query("老人連れて行かなかった？") == ("老人", "昨日老人を連れて行かなかった", False),
    srv.drop_wo_negative_to_positive().get("連れて行ってこなかった") == "連れて行ってきた",
    srv.drop_wo_negative_to_positive().get("連れてこなかった") == "連れてきた",
    srv.parse_event_write("昨日猫病院連れて行った") is None,
    srv.parse_event_write("昨日猫病院連れて行かなかった") is None,
    srv.parse_event_write("昨日猫病院を連れて行った") == ("猫病院", "昨日猫病院を連れて行った"),
))
game1013_correction_state_ok = all((
    srv.experience_index.get("後輩") == ["昨日後輩を連れて行った"],
    srv.experience_index.get("娘") == ["昨日娘を連れて行ってこなかった"],
    srv.experience_index.get("仔猫") == ["昨日仔猫を連れた"],
))
game1013_ok = (
    game1013_parse_ok
    and game1013_correction_state_ok
    and game1013_positive_exact == "昨日養子を連れて行った。"
    and game1013_positive_timeless == "昨日養子を連れて行った。"
    and game1013_positive_polite_query == "昨日養子を連れて行った。"
    and game1013_positive_wrong_time == fallback1013
    and game1013_positive_negative_contradiction == "昨日養子を連れて行った。"
    and game1013_polite_positive_exact == "昨日弟子を連れて行きました。"
    and game1013_polite_positive_casual == "昨日弟子を連れて行きました。"
    and game1013_polite_positive_timeless == "昨日弟子を連れて行きました。"
    and game1013_negative_exact == "昨日老人を連れて行かなかった。"
    and game1013_negative_timeless == "昨日老人を連れて行かなかった。"
    and game1013_negative_polite_query == "昨日老人を連れて行かなかった。"
    and game1013_negative_wrong_time == fallback1013
    and game1013_negative_base_guard == fallback1013
    and game1013_negative_positive_contradiction == "昨日老人を連れて行かなかった。"
    and game1013_polite_negative_exact == "昨日病人を連れて行きませんでした。"
    and game1013_polite_negative_casual == "昨日病人を連れて行きませんでした。"
    and game1013_polite_negative_timeless == "昨日病人を連れて行きませんでした。"
    and game1013_roundtrip_positive_exact == "昨日子猫を連れて行ってきた。"
    and game1013_roundtrip_positive_timeless == "昨日子猫を連れて行ってきた。"
    and game1013_roundtrip_positive_polite == "昨日子猫を連れて行ってきた。"
    and game1013_roundtrip_positive_base == "昨日子猫を連れて行ってきた。"
    and game1013_roundtrip_negative_exact == "昨日子犬を連れて行ってこなかった。"
    and game1013_roundtrip_negative_timeless == "昨日子犬を連れて行ってこなかった。"
    and game1013_roundtrip_negative_polite == "昨日子犬を連れて行ってこなかった。"
    and game1013_roundtrip_negative_base_guard == fallback1013
    and game1013_kuru_negative_exact == "昨日幼猫を連れてこなかった。"
    and game1013_kuru_negative_timeless == "昨日幼猫を連れてこなかった。"
    and game1013_kuru_negative_polite == "昨日幼猫を連れてこなかった。"
    and game1013_kuru_negative_base_guard == fallback1013
    and game1013_base_negative_exact == "昨日老猫を連れなかった。"
    and game1013_base_negative_timeless == "昨日老猫を連れなかった。"
    and game1013_base_negative_polite == "昨日老猫を連れなかった。"
    and game1013_inverse_positive_ack == "はい。"
    and game1013_inverse_positive_query == "昨日後輩を連れて行った。"
    and game1013_inverse_negative_ack == "はい。"
    and game1013_inverse_negative_query == "昨日娘を連れて行ってこなかった。"
    and game1013_kuru_positive_ack == "はい。"
    and game1013_kuru_positive_query == "昨日仔猫を連れた。"
)
print("game1013_wo_drop_transport_ok:", game1013_ok)

print("game761_ok:", game761_ok)
'''
assert s.count(marker)==1
s=s.replace(marker,insert,1)
old='''    "game1012_roundtrip_transport_cancel_ok": game1012_ok,
'''
new='''    "game1012_roundtrip_transport_cancel_ok": game1012_ok,
    "game1013_wo_drop_transport_ok": game1013_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture added')
