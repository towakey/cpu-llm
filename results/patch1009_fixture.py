from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''print("game1008_negative_purpose_movement_ok:", game1008_ok)

print("game761_ok:", game761_ok)
'''
insert='''print("game1008_negative_purpose_movement_ok:", game1008_ok)

#1009 fused negative round-trip purpose movement——`映画見に行ってこなかった`。
# 螺鈿鏡/蒔絵硯/蛇目傘立て/象牙印/銀蒔絵/錫制杯/白磁皿(白磁皿は#1007既存だが exact object 固有 surface で再利用)は insertion 前 grep 0。
fallback1009 = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
post("昨日螺鈿鏡見に行ってこなかった")
game1009_casual_full = post("昨日螺鈿鏡を見に行ってこなかった？")
game1009_casual_fused = post("昨日螺鈿鏡見に行ってこなかった？")
game1009_casual_timeless = post("螺鈿鏡見に行ってこなかった？")
game1009_polite_query = post("昨日螺鈿鏡を見に行ってきませんでしたか？")
game1009_wrong_time = post("一昨日螺鈿鏡を見に行ってこなかった？")
game1009_wrong_action = post("昨日螺鈿鏡を食べに行ってこなかった？")
game1009_plain_negative_guard = post("昨日螺鈿鏡を見に行かなかった？")
game1009_base_action_guard = post("昨日螺鈿鏡を見なかった？")
game1009_positive_contradiction = post("昨日螺鈿鏡を見に行ってきた？")
post("昨日蒔絵硯見に行ってきませんでした")
game1009_polite_write_exact = post("昨日蒔絵硯を見に行ってきませんでしたか？")
game1009_polite_write_casual = post("昨日蒔絵硯見に行ってこなかった？")
game1009_polite_write_timeless = post("蒔絵硯見に行ってこなかった？")
post("昨日蛇目傘立てに行ってこなかった")
game1009_destination_exact = post("昨日蛇目傘立てに行ってこなかった？")
post("昨日象牙印見に行ってこなかった")
game1009_inverse_positive_ack = post("いや、行ってきた")
game1009_inverse_positive_query = post("昨日象牙印を見に行ってきた？")
post("昨日銀蒔絵見に行ってきませんでした")
game1009_full_positive_ack = post("いや、見に行ってきました")
game1009_full_positive_query = post("昨日銀蒔絵を見に行ってきましたか？")
post("昨日錫制杯を見に行ってきた")
game1009_inverse_negative_ack = post("いや、行ってこなかった")
game1009_inverse_negative_query = post("昨日錫制杯を見に行ってこなかった？")
post("昨日白磁皿を見に行ってきました")
game1009_full_negative_ack = post("いや、見に行ってきませんでした")
game1009_full_negative_query = post("昨日白磁皿を見に行ってきませんでしたか？")
game1009_parse_ok = all((
    srv.parse_event_write("昨日螺鈿鏡見に行ってこなかった") == ("螺鈿鏡", "昨日螺鈿鏡を見に行ってこなかった"),
    srv.parse_event_write("昨日蒔絵硯見に行ってきませんでした") == ("蒔絵硯", "昨日蒔絵硯を見に行ってきませんでした"),
    srv.parse_event_write("昨日蛇目傘立てに行ってこなかった") == ("蛇目傘立て", "昨日蛇目傘立てに行ってこなかった"),
    srv.parse_negative_casual_event_query("螺鈿鏡見に行ってこなかった？") == ("螺鈿鏡", "昨日螺鈿鏡を見に行ってこなかった", False),
))
game1009_correction_state_ok = all((
    srv.experience_index.get("象牙印") == ["昨日象牙印を見に行ってきた"],
    srv.experience_index.get("銀蒔絵") == ["昨日銀蒔絵を見に行ってきました"],
    srv.experience_index.get("錫制杯") == ["昨日錫制杯を見に行ってこなかった"],
    srv.experience_index.get("白磁皿") == ["昨日白磁皿を見に行ってきませんでした"],
))
game1009_ok = (
    game1009_parse_ok
    and game1009_correction_state_ok
    and game1009_casual_full == "昨日螺鈿鏡を見に行ってこなかった。"
    and game1009_casual_fused == "昨日螺鈿鏡を見に行ってこなかった。"
    and game1009_casual_timeless == "昨日螺鈿鏡を見に行ってこなかった。"
    and game1009_polite_query == "昨日螺鈿鏡を見に行ってこなかった。"
    and game1009_wrong_time == fallback1009
    and game1009_wrong_action == fallback1009
    and game1009_plain_negative_guard == fallback1009
    and game1009_base_action_guard == fallback1009
    and game1009_positive_contradiction == "昨日螺鈿鏡を見に行ってこなかった。"
    and game1009_polite_write_exact == "昨日蒔絵硯を見に行ってきませんでした。"
    and game1009_polite_write_casual == "昨日蒔絵硯を見に行ってきませんでした。"
    and game1009_polite_write_timeless == "昨日蒔絵硯を見に行ってきませんでした。"
    and game1009_destination_exact == "昨日蛇目傘立てに行ってこなかった。"
    and game1009_inverse_positive_ack == "はい。"
    and game1009_inverse_positive_query == "昨日象牙印を見に行ってきた。"
    and game1009_full_positive_ack == "はい。"
    and game1009_full_positive_query == "昨日銀蒔絵を見に行ってきました。"
    and game1009_inverse_negative_ack == "はい。"
    and game1009_inverse_negative_query == "昨日錫制杯を見に行ってこなかった。"
    and game1009_full_negative_ack == "はい。"
    and game1009_full_negative_query == "昨日白磁皿を見に行ってきませんでした。"
)
print("game1009_negative_roundtrip_purpose_ok:", game1009_ok)

print("game761_ok:", game761_ok)
'''
assert s.count(marker)==1
p.write_text(s.replace(marker,insert,1))
print('fixture added')
