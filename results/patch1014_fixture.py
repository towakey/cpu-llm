from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''print("game1013_wo_drop_transport_ok:", game1013_ok)

print("game761_ok:", game761_ok)
'''
insert='''print("game1013_wo_drop_transport_ok:", game1013_ok)

#1014 持って transport variants。持って行く/持ってくる/行ってくる/base 持つ。
# 雨傘/折り畳み傘/水筒/弁当箱/工具箱/救急箱/懐中電灯/携帯扇風機/保温瓶/防災袋/非常食/お守り/星図は insertion 前 grep 0。
fallback1014 = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
post("昨日雨傘持って行った")
game1014_positive_exact = post("昨日雨傘持って行った？")
game1014_positive_timeless = post("雨傘持って行った？")
game1014_positive_polite_query = post("昨日雨傘持って行きましたか？")
game1014_positive_wrong_time = post("一昨日雨傘持って行った？")
game1014_positive_negative_contradiction = post("昨日雨傘持って行かなかった？")
post("昨日折り畳み傘持って行きました")
game1014_polite_positive_exact = post("昨日折り畳み傘持って行きましたか？")
game1014_polite_positive_casual = post("昨日折り畳み傘持って行った？")
game1014_polite_positive_timeless = post("折り畳み傘持って行った？")
post("昨日水筒持って行かなかった")
game1014_negative_exact = post("昨日水筒持って行かなかった？")
game1014_negative_timeless = post("水筒持って行かなかった？")
game1014_negative_polite_query = post("昨日水筒持って行きませんでしたか？")
game1014_negative_wrong_time = post("一昨日水筒持って行かなかった？")
game1014_negative_base_guard = post("昨日水筒持たなかった？")
game1014_negative_positive_contradiction = post("昨日水筒持って行った？")
post("昨日弁当箱持って行きませんでした")
game1014_polite_negative_exact = post("昨日弁当箱持って行きませんでしたか？")
game1014_polite_negative_casual = post("昨日弁当箱持って行かなかった？")
game1014_polite_negative_timeless = post("弁当箱持って行かなかった？")
post("昨日工具箱持ってきた")
game1014_kuru_positive_exact = post("昨日工具箱持ってきた？")
game1014_kuru_positive_base = post("昨日工具箱持った？")
game1014_kuru_positive_timeless = post("工具箱持ってきた？")
game1014_kuru_positive_polite = post("昨日工具箱持ってきましたか？")
post("昨日星図持ってきました")
game1014_kuru_polite_write_exact = post("昨日星図持ってきましたか？")
game1014_kuru_polite_write_casual = post("昨日星図持ってきた？")
post("昨日救急箱持ってこなかった")
game1014_kuru_negative_exact = post("昨日救急箱持ってこなかった？")
game1014_kuru_negative_timeless = post("救急箱持ってこなかった？")
game1014_kuru_negative_polite = post("昨日救急箱持ってきませんでしたか？")
game1014_kuru_negative_base_guard = post("昨日救急箱持たなかった？")
post("昨日懐中電灯持って行ってきた")
game1014_roundtrip_positive_exact = post("昨日懐中電灯持って行ってきた？")
game1014_roundtrip_positive_timeless = post("懐中電灯持って行ってきた？")
game1014_roundtrip_positive_polite = post("昨日懐中電灯持って行ってきましたか？")
game1014_roundtrip_positive_base = post("昨日懐中電灯持って行った？")
post("昨日携帯扇風機持って行ってこなかった")
game1014_roundtrip_negative_exact = post("昨日携帯扇風機持って行ってこなかった？")
game1014_roundtrip_negative_timeless = post("携帯扇風機持って行ってこなかった？")
game1014_roundtrip_negative_polite = post("昨日携帯扇風機持って行ってきませんでしたか？")
game1014_roundtrip_negative_base_guard = post("昨日携帯扇風機持って行かなかった？")
post("昨日保温瓶持ちませんでした")
game1014_base_negative_exact = post("昨日保温瓶持ちませんでしたか？")
game1014_base_negative_casual = post("昨日保温瓶持たなかった？")
game1014_base_negative_timeless = post("保温瓶持たなかった？")
post("昨日防災袋持って行かなかった")
game1014_inverse_positive_ack = post("いや、持って行った")
game1014_inverse_positive_query = post("昨日防災袋持って行った？")
post("昨日非常食持って行ってきた")
game1014_inverse_negative_ack = post("いや、持って行ってこなかった")
game1014_inverse_negative_query = post("昨日非常食持って行ってこなかった？")
post("昨日お守り持ってこなかった")
game1014_kuru_positive_ack = post("いや、持ってきた")
game1014_kuru_positive_query = post("昨日お守り持ってきた？")
game1014_parse_ok = all((
    srv.parse_event_write("昨日雨傘持って行った") == ("雨傘", "昨日雨傘を持って行った"),
    srv.parse_event_write("昨日水筒持って行かなかった") == ("水筒", "昨日水筒を持って行かなかった"),
    srv.parse_event_write("昨日携帯扇風機持って行ってこなかった") == ("携帯扇風機", "昨日携帯扇風機を持って行ってこなかった"),
    srv.parse_event_write("昨日救急箱持ってこなかった") == ("救急箱", "昨日救急箱を持ってこなかった"),
    srv.parse_event_write("昨日保温瓶持ちませんでした") == ("保温瓶", "昨日保温瓶を持ちませんでした"),
    srv.normalize_event_text("昨日星図を持ってきました") == "昨日星図を持ちました",
    srv.parse_event_write("昨日星図を持ってきました") == ("星図", "昨日星図を持ちました"),
    srv.drop_wo_negative_to_positive().get("持って行ってこなかった") == "持って行ってきた",
    srv.drop_wo_negative_to_positive().get("持ってこなかった") == "持ってきた",
    srv.event_compound_topics("昨日雨傘を持って行った") == [],
    srv.parse_event_write("昨日猫病院持って行った") is None,
    srv.parse_event_write("昨日猫病院持って行かなかった") is None,
))
game1014_correction_state_ok = all((
    srv.experience_index.get("防災袋") == ["昨日防災袋を持って行った"],
    srv.experience_index.get("非常食") == ["昨日非常食を持って行ってこなかった"],
    srv.experience_index.get("お守り") == ["昨日お守りを持った"],
))
game1014_stem_index_ok = not any(
    "持って行" in event
    for event in srv.experience_index.get("行き", [])
)
game1014_ok = (
    game1014_parse_ok
    and game1014_correction_state_ok
    and game1014_stem_index_ok
    and game1014_positive_exact == "昨日雨傘を持って行った。"
    and game1014_positive_timeless == "昨日雨傘を持って行った。"
    and game1014_positive_polite_query == "昨日雨傘を持って行った。"
    and game1014_positive_wrong_time == fallback1014
    and game1014_positive_negative_contradiction == "昨日雨傘を持って行った。"
    and game1014_polite_positive_exact == "昨日折り畳み傘を持って行きました。"
    and game1014_polite_positive_casual == "昨日折り畳み傘を持って行きました。"
    and game1014_polite_positive_timeless == "昨日折り畳み傘を持って行きました。"
    and game1014_negative_exact == "昨日水筒を持って行かなかった。"
    and game1014_negative_timeless == "昨日水筒を持って行かなかった。"
    and game1014_negative_polite_query == "昨日水筒を持って行かなかった。"
    and game1014_negative_wrong_time == fallback1014
    and game1014_negative_base_guard == fallback1014
    and game1014_negative_positive_contradiction == "昨日水筒を持って行かなかった。"
    and game1014_polite_negative_exact == "昨日弁当箱を持って行きませんでした。"
    and game1014_polite_negative_casual == "昨日弁当箱を持って行きませんでした。"
    and game1014_polite_negative_timeless == "昨日弁当箱を持って行きませんでした。"
    and game1014_kuru_positive_exact == "昨日工具箱を持った。"
    and game1014_kuru_positive_base == "昨日工具箱を持った。"
    and game1014_kuru_positive_timeless == "昨日工具箱を持った。"
    and game1014_kuru_positive_polite == "昨日工具箱を持った。"
    and game1014_kuru_polite_write_exact == "昨日星図を持ちました。"
    and game1014_kuru_polite_write_casual == "昨日星図を持ちました。"
    and game1014_kuru_negative_exact == "昨日救急箱を持ってこなかった。"
    and game1014_kuru_negative_timeless == "昨日救急箱を持ってこなかった。"
    and game1014_kuru_negative_polite == "昨日救急箱を持ってこなかった。"
    and game1014_kuru_negative_base_guard == fallback1014
    and game1014_roundtrip_positive_exact == "昨日懐中電灯を持って行ってきた。"
    and game1014_roundtrip_positive_timeless == "昨日懐中電灯を持って行ってきた。"
    and game1014_roundtrip_positive_polite == "昨日懐中電灯を持って行ってきた。"
    and game1014_roundtrip_positive_base == "昨日懐中電灯を持って行ってきた。"
    and game1014_roundtrip_negative_exact == "昨日携帯扇風機を持って行ってこなかった。"
    and game1014_roundtrip_negative_timeless == "昨日携帯扇風機を持って行ってこなかった。"
    and game1014_roundtrip_negative_polite == "昨日携帯扇風機を持って行ってこなかった。"
    and game1014_roundtrip_negative_base_guard == fallback1014
    and game1014_base_negative_exact == "昨日保温瓶を持ちませんでした。"
    and game1014_base_negative_casual == "昨日保温瓶を持ちませんでした。"
    and game1014_base_negative_timeless == "昨日保温瓶を持ちませんでした。"
    and game1014_inverse_positive_ack == "はい。"
    and game1014_inverse_positive_query == "昨日防災袋を持って行った。"
    and game1014_inverse_negative_ack == "はい。"
    and game1014_inverse_negative_query == "昨日非常食を持って行ってこなかった。"
    and game1014_kuru_positive_ack == "はい。"
    and game1014_kuru_positive_query == "昨日お守りを持った。"
)
print("game1014_motte_transport_ok:", game1014_ok)

print("game761_ok:", game761_ok)
'''
assert s.count(marker)==1
s=s.replace(marker,insert,1)
old='''    "game1013_wo_drop_transport_ok": game1013_ok,
'''
new='''    "game1013_wo_drop_transport_ok": game1013_ok,
    "game1014_motte_transport_ok": game1014_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture added')
