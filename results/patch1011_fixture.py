from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''print("game1010_directional_negative_movement_ok:", game1010_ok)

print("game761_ok:", game761_ok)
'''
insert='''print("game1010_directional_negative_movement_ok:", game1010_ok)

#1011 transport negative——`連れて行かなかった` と stem-index corruption。
# 盲導犬/保護猫/飼い犬/甥/姪/老犬は insertion 前 grep 0。
fallback1011 = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
post("昨日盲導犬を連れて行かなかった")
game1011_casual_exact = post("昨日盲導犬を連れて行かなかった？")
game1011_casual_timeless = post("盲導犬を連れて行かなかった？")
game1011_polite_query = post("昨日盲導犬を連れて行きませんでしたか？")
game1011_wrong_time = post("一昨日盲導犬を連れて行かなかった？")
game1011_base_action_guard = post("昨日盲導犬を連れなかった？")
game1011_positive_contradiction = post("昨日盲導犬を連れて行った？")
post("昨日保護猫を連れて行きませんでした")
game1011_polite_write_exact = post("昨日保護猫を連れて行きませんでしたか？")
game1011_polite_write_casual = post("昨日保護猫を連れて行かなかった？")
game1011_polite_write_timeless = post("保護猫を連れて行かなかった？")
post("昨日飼い犬を連れてこなかった")
game1011_kuru_exact = post("昨日飼い犬を連れてこなかった？")
game1011_kuru_polite_query = post("昨日飼い犬を連れてきませんでしたか？")
game1011_kuru_timeless = post("飼い犬を連れてこなかった？")
post("昨日甥を連れて行かなかった")
game1011_inverse_positive_ack = post("いや、連れて行った")
game1011_inverse_positive_query = post("昨日甥を連れて行った？")
post("昨日姪を連れて行った")
game1011_inverse_negative_ack = post("いや、連れて行かなかった")
game1011_inverse_negative_query = post("昨日姪を連れて行かなかった？")
post("昨日老犬を連れて行きませんでした")
game1011_full_positive_ack = post("いや、連れて行きました")
game1011_full_positive_query = post("昨日老犬を連れて行きましたか？")
game1011_parse_ok = all((
    srv.parse_event_write("昨日盲導犬を連れて行かなかった") == ("盲導犬", "昨日盲導犬を連れて行かなかった"),
    srv.parse_event_write("昨日保護猫を連れて行きませんでした") == ("保護猫", "昨日保護猫を連れて行きませんでした"),
    srv.parse_event_write("昨日飼い犬を連れてこなかった") == ("飼い犬", "昨日飼い犬を連れてこなかった"),
    srv.parse_negative_casual_event_query("盲導犬を連れて行かなかった？") == ("盲導犬", "昨日盲導犬を連れて行かなかった", False),
    srv.parse_event_write("昨日映画を見て寝なかった") is None,
    srv.event_compound_topics("昨日姪を連れて行った") == [],
))
game1011_correction_state_ok = all((
    srv.experience_index.get("甥") == ["昨日甥を連れて行った"],
    srv.experience_index.get("姪") == ["昨日姪を連れて行かなかった"],
    srv.experience_index.get("老犬") == ["昨日老犬を連れて行きました"],
))
game1011_stem_index_ok = not any(
    "連れて行" in event
    for event in srv.experience_index.get("行き", [])
)
game1011_ok = (
    game1011_parse_ok
    and game1011_correction_state_ok
    and game1011_stem_index_ok
    and game1011_casual_exact == "昨日盲導犬を連れて行かなかった。"
    and game1011_casual_timeless == "昨日盲導犬を連れて行かなかった。"
    and game1011_polite_query == "昨日盲導犬を連れて行かなかった。"
    and game1011_wrong_time == fallback1011
    and game1011_base_action_guard == fallback1011
    and game1011_positive_contradiction == "昨日盲導犬を連れて行かなかった。"
    and game1011_polite_write_exact == "昨日保護猫を連れて行きませんでした。"
    and game1011_polite_write_casual == "昨日保護猫を連れて行きませんでした。"
    and game1011_polite_write_timeless == "昨日保護猫を連れて行きませんでした。"
    and game1011_kuru_exact == "昨日飼い犬を連れてこなかった。"
    and game1011_kuru_polite_query == "昨日飼い犬を連れてこなかった。"
    and game1011_kuru_timeless == "昨日飼い犬を連れてこなかった。"
    and game1011_inverse_positive_ack == "はい。"
    and game1011_inverse_positive_query == "昨日甥を連れて行った。"
    and game1011_inverse_negative_ack == "はい。"
    and game1011_inverse_negative_query == "昨日姪を連れて行かなかった。"
    and game1011_full_positive_ack == "はい。"
    and game1011_full_positive_query == "昨日老犬を連れて行きました。"
)
print("game1011_transport_negative_ok:", game1011_ok)

print("game761_ok:", game761_ok)
'''
assert s.count(marker)==1
s=s.replace(marker,insert,1)
old='''    "game1010_directional_negative_movement_ok": game1010_ok,
'''
new='''    "game1010_directional_negative_movement_ok": game1010_ok,
    "game1011_transport_negative_ok": game1011_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture added')
