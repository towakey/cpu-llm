from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''print("game1014_motte_transport_ok:", game1014_ok)

print("game761_ok:", game761_ok)
'''
insert='''print("game1014_motte_transport_ok:", game1014_ok)

#1015 future wo-drop transport plan と wo-drop nominal cancellation。
# 幼児/保護児/寝袋/防寒着/幼犬/防寒具/子牛/保存食/影絵芝居は insertion 前 grep 0。
fallback1015 = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
post("明日幼児連れて行ってくる")
game1015_roundtrip_casual_exact = post("明日幼児連れて行ってくる？")
game1015_roundtrip_casual_polite = post("明日幼児連れて行ってきますか？")
game1015_roundtrip_casual_timeless = post("幼児連れて行ってくる？")
game1015_roundtrip_wrong_time = post("明後日幼児連れて行ってくる？")
post("明日保護児連れて行ってきます")
game1015_roundtrip_polite_exact = post("明日保護児連れて行ってきますか？")
game1015_roundtrip_polite_casual = post("明日保護児連れて行ってくる？")
game1015_roundtrip_polite_timeless = post("保護児連れて行ってくる？")
post("明日寝袋持って行ってくる")
game1015_motte_roundtrip_casual_exact = post("明日寝袋持って行ってくる？")
game1015_motte_roundtrip_casual_polite = post("明日寝袋持って行ってきますか？")
game1015_motte_roundtrip_casual_timeless = post("寝袋持って行ってくる？")
post("明日防寒着持って行ってきます")
game1015_motte_roundtrip_polite_exact = post("明日防寒着持って行ってきますか？")
game1015_motte_roundtrip_polite_casual = post("明日防寒着持って行ってくる？")
game1015_motte_roundtrip_polite_timeless = post("防寒着持って行ってくる？")
post("明日幼犬連れて行く")
game1015_iku_casual_exact = post("明日幼犬連れて行く？")
game1015_iku_casual_polite = post("明日幼犬連れて行きますか？")
game1015_iku_casual_timeless = post("幼犬連れて行く？")
post("明日防寒具持って行く")
game1015_motte_iku_exact = post("明日防寒具持って行く？")
game1015_motte_iku_polite = post("明日防寒具持って行きますか？")
game1015_motte_iku_timeless = post("防寒具持って行く？")
post("明日子牛連れてくる")
game1015_kuru_exact = post("明日子牛連れてくる？")
game1015_kuru_polite = post("明日子牛連れてきますか？")
game1015_kuru_timeless = post("子牛連れてくる？")
post("明日保存食持ってくる")
game1015_motte_kuru_exact = post("明日保存食持ってくる？")
game1015_motte_kuru_polite = post("明日保存食持ってきますか？")
game1015_motte_kuru_timeless = post("保存食持ってくる？")
post("明日幼児連れて行ってくる")
game1015_cancel_before = post("明日幼児連れて行ってくる？")
game1015_explicit_cancel_ack = post("やっぱり明日幼児を連れて行ってくるのやめた")
game1015_explicit_cancel_query = post("明日幼児連れて行ってくる？")
post("明日幼児連れて行ってくる")
game1015_dropwo_cancel_ack = post("やっぱり明日幼児連れて行ってくるのやめた")
game1015_dropwo_cancel_query = post("明日幼児連れて行ってくる？")
game1015_dropwo_cancel_state = srv.experience_index.get("幼児") is None
post("明日影絵芝居見る")
game1015_object_cancel_ack = post("やっぱり明日影絵芝居見るのやめた")
game1015_object_cancel_query = post("明日影絵芝居見る？")
game1015_object_cancel_state = srv.experience_index.get("影絵芝居") is None
game1015_cancel_repeated_fallback = post("やっぱり明日影絵芝居見るのやめた")
game1015_cancel_garbage_guard = srv.experience_index.get("やっぱり明日影絵芝居") is None
game1015_parse_ok = all((
    srv.parse_event_write("明日幼児連れて行ってくる") == ("幼児", "明日幼児を連れて行ってくる予定"),
    srv.parse_event_write("明日保護児連れて行ってきます") == ("保護児", "明日保護児を連れて行ってきます"),
    srv.parse_event_write("明日寝袋持って行ってくる") == ("寝袋", "明日寝袋を持って行ってくる予定"),
    srv.parse_future_yesno_plan_query("明日幼児連れて行ってくる") is None,
    srv.parse_future_yesno_plan_query("明日防寒着持って行ってきますか？") == ("明日", "防寒着", "持って行ってきます"),
    srv.parse_future_yesno_plan_query("幼児連れて行ってくる？") == (None, "幼児", "連れて行ってくる"),
    srv.EVENT_DROP_WO_NOMINAL_CANCEL_RE.fullmatch("明日幼児連れて行ってくるのやめた").group("action") == "連れて行ってくる",
    srv.parse_event_write("明日幼児連れて行ってくるのやめた") is None,
))
game1015_ok = (
    game1015_parse_ok
    and game1015_dropwo_cancel_state
    and game1015_object_cancel_state
    and game1015_cancel_garbage_guard
    and game1015_roundtrip_casual_exact == "はい。明日幼児を連れて行ってくる予定。"
    and game1015_roundtrip_casual_polite == "はい。明日幼児を連れて行ってくる予定。"
    and game1015_roundtrip_casual_timeless == "はい。明日幼児を連れて行ってくる予定。"
    and game1015_roundtrip_wrong_time == "その予定は覚えていません。"
    and game1015_roundtrip_polite_exact == "はい。明日保護児を連れて行ってきます。"
    and game1015_roundtrip_polite_casual == "はい。明日保護児を連れて行ってきます。"
    and game1015_roundtrip_polite_timeless == "はい。明日保護児を連れて行ってきます。"
    and game1015_motte_roundtrip_casual_exact == "はい。明日寝袋を持って行ってくる予定。"
    and game1015_motte_roundtrip_casual_polite == "はい。明日寝袋を持って行ってくる予定。"
    and game1015_motte_roundtrip_casual_timeless == "はい。明日寝袋を持って行ってくる予定。"
    and game1015_motte_roundtrip_polite_exact == "はい。明日防寒着を持って行ってきます。"
    and game1015_motte_roundtrip_polite_casual == "はい。明日防寒着を持って行ってきます。"
    and game1015_motte_roundtrip_polite_timeless == "はい。明日防寒着を持って行ってきます。"
    and game1015_iku_casual_exact == "はい。明日幼犬を連れて行く予定。"
    and game1015_iku_casual_polite == "はい。明日幼犬を連れて行く予定。"
    and game1015_iku_casual_timeless == "はい。明日幼犬を連れて行く予定。"
    and game1015_motte_iku_exact == "はい。明日防寒具を持って行く予定。"
    and game1015_motte_iku_polite == "はい。明日防寒具を持って行く予定。"
    and game1015_motte_iku_timeless == "はい。明日防寒具を持って行く予定。"
    and game1015_kuru_exact == "はい。明日子牛を連れてくる予定。"
    and game1015_kuru_polite == "はい。明日子牛を連れてくる予定。"
    and game1015_kuru_timeless == "はい。明日子牛を連れてくる予定。"
    and game1015_motte_kuru_exact == "はい。明日保存食を持ってくる予定。"
    and game1015_motte_kuru_polite == "はい。明日保存食を持ってくる予定。"
    and game1015_motte_kuru_timeless == "はい。明日保存食を持ってくる予定。"
    and game1015_cancel_before == "はい。明日幼児を連れて行ってくる予定。"
    and game1015_explicit_cancel_ack == "はい。"
    and game1015_explicit_cancel_query == "その予定は覚えていません。"
    and game1015_dropwo_cancel_ack == "はい。"
    and game1015_dropwo_cancel_query == "その予定は覚えていません。"
    and game1015_object_cancel_ack == "はい。"
    and game1015_object_cancel_query == "その予定は覚えていません。"
    and game1015_cancel_repeated_fallback == fallback1015
)
print("game1015_future_transport_dropwo_ok:", game1015_ok)

print("game761_ok:", game761_ok)
'''
assert s.count(marker)==1
s=s.replace(marker,insert,1)
old='''    "game1014_motte_transport_ok": game1014_ok,
'''
new='''    "game1014_motte_transport_ok": game1014_ok,
    "game1015_future_transport_dropwo_ok": game1015_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture added')
