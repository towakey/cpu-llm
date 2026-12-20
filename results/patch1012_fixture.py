from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''print("game1011_transport_negative_ok:", game1011_ok)

print("game761_ok:", game761_ok)
'''
insert='''print("game1011_transport_negative_ok:", game1011_ok)

#1012 compound round-trip transport と particleless nominal cancellation。
# 双子/園児/仔犬/迷子/患者/乳児/愛猫/腹話術/野外劇は insertion 前 grep 0。
fallback1012 = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
post("昨日双子を連れて行ってきた")
game1012_positive_exact = post("昨日双子を連れて行ってきた？")
game1012_positive_timeless = post("双子を連れて行ってきた？")
game1012_positive_polite_query = post("昨日双子を連れて行ってきましたか？")
game1012_positive_wrong_time = post("一昨日双子を連れて行ってきた？")
game1012_positive_base_entailment = post("昨日双子を連れて行った？")
game1012_positive_negative_contradiction = post("昨日双子を連れて行ってこなかった？")
post("昨日園児を連れて行ってきました")
game1012_polite_positive_exact = post("昨日園児を連れて行ってきましたか？")
game1012_polite_positive_casual = post("昨日園児を連れて行ってきた？")
game1012_polite_positive_timeless = post("園児を連れて行ってきた？")
post("昨日仔犬を連れて行ってこなかった")
game1012_negative_exact = post("昨日仔犬を連れて行ってこなかった？")
game1012_negative_timeless = post("仔犬を連れて行ってこなかった？")
game1012_negative_polite_query = post("昨日仔犬を連れて行ってきませんでしたか？")
game1012_negative_wrong_time = post("一昨日仔犬を連れて行ってこなかった？")
game1012_negative_base_guard = post("昨日仔犬を連れて行かなかった？")
game1012_negative_positive_contradiction = post("昨日仔犬を連れて行ってきた？")
post("昨日迷子を連れて行ってきませんでした")
game1012_polite_negative_exact = post("昨日迷子を連れて行ってきませんでしたか？")
game1012_polite_negative_casual = post("昨日迷子を連れて行ってこなかった？")
game1012_polite_negative_timeless = post("迷子を連れて行ってこなかった？")
post("昨日患者を連れて行ってこなかった")
game1012_inverse_positive_ack = post("いや、連れて行ってきた")
game1012_inverse_positive_query = post("昨日患者を連れて行ってきた？")
post("昨日乳児を連れて行ってきた")
game1012_inverse_negative_ack = post("いや、連れて行ってこなかった")
game1012_inverse_negative_query = post("昨日乳児を連れて行ってこなかった？")
post("昨日愛猫を連れて行ってきませんでした")
game1012_full_positive_ack = post("いや、連れて行ってきました")
game1012_full_positive_query = post("昨日愛猫を連れて行ってきましたか？")
post("明日双子を連れて行ってくる")
game1012_future_before_cancel = post("明日双子を連れて行ってくる？")
game1012_particleless_cancel_ack = post("やっぱり明日双子を連れて行ってくるのやめた")
game1012_particleless_cancel_query = post("明日双子を連れて行ってくる？")
game1012_particleless_cancel_state = srv.experience_index.get("双子") == ["昨日双子を連れて行ってきた"]
post("明日腹話術を見る")
game1012_object_cancel_ack = post("やっぱり明日腹話術を見るのやめた")
game1012_object_cancel_query = post("明日腹話術を見る？")
game1012_object_cancel_state = srv.experience_index.get("腹話術") is None
game1012_cancel_repeated_fallback = post("やっぱり明日腹話術を見るのやめた")
game1012_cancel_garbage_guard = srv.experience_index.get("やっぱり明日腹話術") is None
post("明日野外劇を見る")
game1012_particled_cancel_ack = post("やっぱり明日野外劇を見るのをやめた")
game1012_particled_cancel_query = post("明日野外劇を見る？")
game1012_parse_ok = all((
    srv.parse_event_write("昨日双子を連れて行ってきた") == ("双子", "昨日双子を連れて行ってきた"),
    srv.parse_event_write("昨日仔犬を連れて行ってこなかった") == ("仔犬", "昨日仔犬を連れて行ってこなかった"),
    srv.parse_event_write("明日双子を連れて行ってくる") == ("双子", "明日双子を連れて行ってくる予定"),
    srv.EVENT_PLAN_CANCEL_RE.fullmatch("明日双子を連れて行ってくるのやめた").group("action") == "連れて行ってくる",
    srv.parse_event_write("明日双子を連れて行ってくるのやめた") is None,
    srv.event_compound_topics("昨日双子を連れて行ってきた") == [],
))
game1012_correction_state_ok = all((
    srv.experience_index.get("患者") == ["昨日患者を連れて行ってきた"],
    srv.experience_index.get("乳児") == ["昨日乳児を連れて行ってこなかった"],
    srv.experience_index.get("愛猫") == ["昨日愛猫を連れて行ってきました"],
))
game1012_stem_index_ok = not any(
    "連れて行って" in event
    for event in srv.experience_index.get("行き", [])
)
game1012_ok = (
    game1012_parse_ok
    and game1012_correction_state_ok
    and game1012_stem_index_ok
    and game1012_particleless_cancel_state
    and game1012_object_cancel_state
    and game1012_cancel_garbage_guard
    and game1012_positive_exact == "昨日双子を連れて行ってきた。"
    and game1012_positive_timeless == "昨日双子を連れて行ってきた。"
    and game1012_positive_polite_query == "昨日双子を連れて行ってきた。"
    and game1012_positive_wrong_time == fallback1012
    and game1012_positive_base_entailment == "昨日双子を連れて行ってきた。"
    and game1012_positive_negative_contradiction == "昨日双子を連れて行ってきた。"
    and game1012_polite_positive_exact == "昨日園児を連れて行ってきました。"
    and game1012_polite_positive_casual == "昨日園児を連れて行ってきました。"
    and game1012_polite_positive_timeless == "昨日園児を連れて行ってきました。"
    and game1012_negative_exact == "昨日仔犬を連れて行ってこなかった。"
    and game1012_negative_timeless == "昨日仔犬を連れて行ってこなかった。"
    and game1012_negative_polite_query == "昨日仔犬を連れて行ってこなかった。"
    and game1012_negative_wrong_time == fallback1012
    and game1012_negative_base_guard == fallback1012
    and game1012_negative_positive_contradiction == "昨日仔犬を連れて行ってこなかった。"
    and game1012_polite_negative_exact == "昨日迷子を連れて行ってきませんでした。"
    and game1012_polite_negative_casual == "昨日迷子を連れて行ってきませんでした。"
    and game1012_polite_negative_timeless == "昨日迷子を連れて行ってきませんでした。"
    and game1012_inverse_positive_ack == "はい。"
    and game1012_inverse_positive_query == "昨日患者を連れて行ってきた。"
    and game1012_inverse_negative_ack == "はい。"
    and game1012_inverse_negative_query == "昨日乳児を連れて行ってこなかった。"
    and game1012_full_positive_ack == "はい。"
    and game1012_full_positive_query == "昨日愛猫を連れて行ってきました。"
    and game1012_future_before_cancel == "はい。明日双子を連れて行ってくる予定。"
    and game1012_particleless_cancel_ack == "はい。"
    and game1012_particleless_cancel_query == "その予定は覚えていません。"
    and game1012_object_cancel_ack == "はい。"
    and game1012_object_cancel_query == "その予定は覚えていません。"
    and game1012_cancel_repeated_fallback == fallback1012
    and game1012_particled_cancel_ack == "はい。"
    and game1012_particled_cancel_query == "その予定は覚えていません。"
)
print("game1012_roundtrip_transport_cancel_ok:", game1012_ok)

print("game761_ok:", game761_ok)
'''
assert s.count(marker)==1
s=s.replace(marker,insert,1)
old='''    "game1011_transport_negative_ok": game1011_ok,
'''
new='''    "game1011_transport_negative_ok": game1011_ok,
    "game1012_roundtrip_transport_cancel_ok": game1012_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture added')
