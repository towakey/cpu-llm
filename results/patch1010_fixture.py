from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''print("game1009_negative_roundtrip_purpose_ok:", game1009_ok)

print("game761_ok:", game761_ok)
'''
insert='''print("game1009_negative_roundtrip_purpose_ok:", game1009_ok)

#1010 directional te-come negative movement——`入って/帰って/出てこなかった`。
# 北坑道/山荘/地下倉庫/西坑道/東坑道/湖畔荘/地下書庫は insertion 前 grep 0。
fallback1010 = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
post("昨日北坑道に入ってこなかった")
game1010_enter_exact = post("昨日北坑道に入ってこなかった？")
game1010_enter_timeless = post("北坑道に入ってこなかった？")
game1010_enter_polite_query = post("昨日北坑道に入ってきませんでしたか？")
game1010_enter_wrong_time = post("一昨日北坑道に入ってこなかった？")
game1010_enter_plain_guard = post("昨日北坑道に入らなかった？")
game1010_enter_wrong_particle = post("昨日北坑道から入ってこなかった？")
game1010_enter_positive_contradiction = post("昨日北坑道に入った？")
post("昨日山荘に帰ってきませんでした")
game1010_return_exact = post("昨日山荘に帰ってきませんでしたか？")
game1010_return_casual_query = post("昨日山荘に帰ってこなかった？")
game1010_return_timeless = post("山荘に帰ってこなかった？")
game1010_return_plain_guard = post("昨日山荘に帰らなかった？")
post("昨日地下倉庫から出てこなかった")
game1010_exit_exact = post("昨日地下倉庫から出てこなかった？")
game1010_exit_polite_query = post("昨日地下倉庫から出てきませんでしたか？")
game1010_exit_plain_guard = post("昨日地下倉庫から出なかった？")
game1010_exit_wrong_particle = post("昨日地下倉庫に出てこなかった？")
post("昨日西坑道に入ってこなかった")
game1010_inverse_positive_ack = post("いや、入った")
game1010_inverse_positive_query = post("昨日西坑道に入った？")
post("昨日東坑道に入ってきませんでした")
game1010_full_positive_ack = post("いや、入ってきました")
game1010_full_positive_query = post("昨日東坑道に入ってきましたか？")
post("昨日湖畔荘に帰ってきた")
game1010_inverse_negative_ack = post("いや、帰ってこなかった")
game1010_inverse_negative_query = post("昨日湖畔荘に帰ってこなかった？")
post("昨日地下書庫から出てきました")
game1010_full_negative_ack = post("いや、出てきませんでした")
game1010_full_negative_query = post("昨日地下書庫から出てきませんでしたか？")
game1010_parse_ok = all((
    srv.parse_event_write("昨日北坑道に入ってこなかった") == ("北坑道", "昨日北坑道に入ってこなかった"),
    srv.parse_event_write("昨日山荘に帰ってきませんでした") == ("山荘", "昨日山荘に帰ってきませんでした"),
    srv.parse_event_write("昨日地下倉庫から出てこなかった") == ("地下倉庫", "昨日地下倉庫から出てこなかった"),
    srv.parse_event_write("昨日北坑道に入ってきました") == ("北坑道", "昨日北坑道に入りました"),
    srv.parse_event_write("昨日山荘に帰ってきました") == ("山荘", "昨日山荘に帰りました"),
    srv.parse_negative_casual_event_query("北坑道に入ってこなかった？") == ("北坑道", "昨日北坑道に入ってこなかった", False),
))
game1010_correction_state_ok = all((
    srv.experience_index.get("西坑道") == ["昨日西坑道に入った"],
    srv.experience_index.get("東坑道") == ["昨日東坑道に入りました"],
    srv.experience_index.get("湖畔荘") == ["昨日湖畔荘に帰ってこなかった"],
    srv.experience_index.get("地下書庫") == ["昨日地下書庫から出てきませんでした"],
))
game1010_ok = (
    game1010_parse_ok
    and game1010_correction_state_ok
    and game1010_enter_exact == "昨日北坑道に入ってこなかった。"
    and game1010_enter_timeless == "昨日北坑道に入ってこなかった。"
    and game1010_enter_polite_query == "昨日北坑道に入ってこなかった。"
    and game1010_enter_wrong_time == fallback1010
    and game1010_enter_plain_guard == fallback1010
    and game1010_enter_wrong_particle == fallback1010
    and game1010_enter_positive_contradiction == "昨日北坑道に入ってこなかった。"
    and game1010_return_exact == "昨日山荘に帰ってきませんでした。"
    and game1010_return_casual_query == "昨日山荘に帰ってきませんでした。"
    and game1010_return_timeless == "昨日山荘に帰ってきませんでした。"
    and game1010_return_plain_guard == fallback1010
    and game1010_exit_exact == "昨日地下倉庫から出てこなかった。"
    and game1010_exit_polite_query == "昨日地下倉庫から出てこなかった。"
    and game1010_exit_plain_guard == fallback1010
    and game1010_exit_wrong_particle == fallback1010
    and game1010_inverse_positive_ack == "はい。"
    and game1010_inverse_positive_query == "昨日西坑道に入った。"
    and game1010_full_positive_ack == "はい。"
    and game1010_full_positive_query == "昨日東坑道に入りました。"
    and game1010_inverse_negative_ack == "はい。"
    and game1010_inverse_negative_query == "昨日湖畔荘に帰ってこなかった。"
    and game1010_full_negative_ack == "はい。"
    and game1010_full_negative_query == "昨日地下書庫から出てきませんでした。"
)
print("game1010_directional_negative_movement_ok:", game1010_ok)

print("game761_ok:", game761_ok)
'''
assert s.count(marker)==1
s=s.replace(marker,insert,1)
old='''    "game1009_negative_roundtrip_purpose_ok": game1009_ok,
'''
new='''    "game1009_negative_roundtrip_purpose_ok": game1009_ok,
    "game1010_directional_negative_movement_ok": game1010_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture added')
