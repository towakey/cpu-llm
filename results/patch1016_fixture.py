from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''print("game1015_future_transport_dropwo_ok:", game1015_ok)

print("game761_ok:", game761_ok)
'''
insert='''print("game1015_future_transport_dropwo_ok:", game1015_ok)

#1016 transport 来 orthographic variants。連れて来た/持って来る を standard くる surface へ canonicalize。
# 幼鳥/雛鳥/子鹿/若犬/仔鹿/子羊/子馬/保温袋/救急袋/防寒帽/非常灯/乾燥食/仔山羊は insertion 前 grep 0。
post("昨日幼鳥連れて来た")
game1016_tsure_simple_exact = post("昨日幼鳥連れて来た？")
game1016_tsure_standard = post("昨日幼鳥連れてきた？")
game1016_tsure_timeless = post("幼鳥連れて来た？")
game1016_tsure_base = post("昨日幼鳥連れた？")
post("昨日雛鳥連れて来ました")
game1016_tsure_polite_exact = post("昨日雛鳥連れて来ましたか？")
game1016_tsure_polite_standard = post("昨日雛鳥連れてきましたか？")
game1016_tsure_polite_casual = post("昨日雛鳥連れた？")
post("昨日子鹿連れて行って来た")
game1016_tsure_roundtrip_exact = post("昨日子鹿連れて行って来た？")
game1016_tsure_roundtrip_standard = post("昨日子鹿連れて行ってきた？")
game1016_tsure_roundtrip_timeless = post("子鹿連れて行って来た？")
post("昨日若犬連れて来なかった")
game1016_tsure_negative_exact = post("昨日若犬連れて来なかった？")
game1016_tsure_negative_standard = post("昨日若犬連れてこなかった？")
game1016_tsure_negative_polite = post("昨日若犬連れて来ませんでしたか？")
post("昨日仔鹿連れて来ませんでした")
game1016_tsure_polite_negative_exact = post("昨日仔鹿連れて来ませんでしたか？")
game1016_tsure_polite_negative_standard = post("昨日仔鹿連れてきませんでしたか？")
game1016_tsure_polite_negative_casual = post("昨日仔鹿連れてこなかった？")
post("明日子羊連れて来る")
game1016_future_simple_exact = post("明日子羊連れて来る？")
game1016_future_simple_standard = post("明日子羊連れてくる？")
game1016_future_simple_polite = post("明日子羊連れて来ますか？")
post("明日子馬連れて行って来る")
game1016_future_roundtrip_before = post("明日子馬連れて行って来る？")
game1016_future_roundtrip_standard = post("明日子馬連れて行ってくる？")
game1016_cancel_ack = post("やっぱり明日子馬連れて行って来るのやめた")
game1016_cancel_query = post("明日子馬連れて行ってくる？")
game1016_cancel_state = srv.experience_index.get("子馬") is None
post("昨日保温袋持って来た")
game1016_motte_simple_exact = post("昨日保温袋持って来た？")
game1016_motte_simple_standard = post("昨日保温袋持ってきた？")
game1016_motte_simple_base = post("昨日保温袋持った？")
post("昨日乾燥食持って来ました")
game1016_motte_polite_exact = post("昨日乾燥食持って来ましたか？")
game1016_motte_polite_standard = post("昨日乾燥食持ってきましたか？")
post("昨日救急袋持って行って来た")
game1016_motte_roundtrip_exact = post("昨日救急袋持って行って来た？")
game1016_motte_roundtrip_standard = post("昨日救急袋持って行ってきた？")
post("昨日防寒帽持って来なかった")
game1016_motte_negative_exact = post("昨日防寒帽持って来なかった？")
game1016_motte_negative_standard = post("昨日防寒帽持ってこなかった？")
post("明日非常灯持って来る")
game1016_motte_future_exact = post("明日非常灯持って来る？")
game1016_motte_future_standard = post("明日非常灯持ってくる？")
post("昨日仔山羊連れて行って来た")
game1016_correction_ack = post("いや、連れて行って来なかった")
game1016_correction_exact = post("昨日仔山羊連れて行って来なかった？")
game1016_correction_standard = post("昨日仔山羊連れて行ってこなかった？")
game1016_correction_state = srv.experience_index.get("仔山羊") == ["昨日仔山羊を連れて行ってこなかった"]
game1016_parse_ok = all((
    srv.parse_event_write("昨日幼鳥連れて来た") == ("幼鳥", "昨日幼鳥を連れた"),
    srv.parse_event_write("昨日子鹿連れて行って来た") == ("子鹿", "昨日子鹿を連れて行ってきた"),
    srv.parse_event_write("昨日若犬連れて来なかった") == ("若犬", "昨日若犬を連れてこなかった"),
    srv.parse_event_write("昨日乾燥食持って来ました") == ("乾燥食", "昨日乾燥食を持ちました"),
    srv.parse_future_yesno_plan_query("明日子羊連れて来る？") == ("明日", "子羊", "連れてくる"),
    srv.parse_future_yesno_plan_query("明日子馬連れて行って来ますか？") == ("明日", "子馬", "連れて行ってきます"),
    srv.normalize_transport_kuru_orthography("連れて来ませんでした") == "連れてきませんでした",
    srv.parse_event_write("明日子馬連れて行って来るのやめた") is None,
))
game1016_ok = (
    game1016_parse_ok
    and game1016_cancel_state
    and game1016_correction_state
    and game1016_tsure_simple_exact == "昨日幼鳥を連れた。"
    and game1016_tsure_standard == "昨日幼鳥を連れた。"
    and game1016_tsure_timeless == "昨日幼鳥を連れた。"
    and game1016_tsure_base == "昨日幼鳥を連れた。"
    and game1016_tsure_polite_exact == "昨日雛鳥を連れました。"
    and game1016_tsure_polite_standard == "昨日雛鳥を連れました。"
    and game1016_tsure_polite_casual == "昨日雛鳥を連れました。"
    and game1016_tsure_roundtrip_exact == "昨日子鹿を連れて行ってきた。"
    and game1016_tsure_roundtrip_standard == "昨日子鹿を連れて行ってきた。"
    and game1016_tsure_roundtrip_timeless == "昨日子鹿を連れて行ってきた。"
    and game1016_tsure_negative_exact == "昨日若犬を連れてこなかった。"
    and game1016_tsure_negative_standard == "昨日若犬を連れてこなかった。"
    and game1016_tsure_negative_polite == "昨日若犬を連れてこなかった。"
    and game1016_tsure_polite_negative_exact == "昨日仔鹿を連れてきませんでした。"
    and game1016_tsure_polite_negative_standard == "昨日仔鹿を連れてきませんでした。"
    and game1016_tsure_polite_negative_casual == "昨日仔鹿を連れてきませんでした。"
    and game1016_future_simple_exact == "はい。明日子羊を連れてくる予定。"
    and game1016_future_simple_standard == "はい。明日子羊を連れてくる予定。"
    and game1016_future_simple_polite == "はい。明日子羊を連れてくる予定。"
    and game1016_future_roundtrip_before == "はい。明日子馬を連れて行ってくる予定。"
    and game1016_future_roundtrip_standard == "はい。明日子馬を連れて行ってくる予定。"
    and game1016_cancel_ack == "はい。"
    and game1016_cancel_query == "その予定は覚えていません。"
    and game1016_motte_simple_exact == "昨日保温袋を持った。"
    and game1016_motte_simple_standard == "昨日保温袋を持った。"
    and game1016_motte_simple_base == "昨日保温袋を持った。"
    and game1016_motte_polite_exact == "昨日乾燥食を持ちました。"
    and game1016_motte_polite_standard == "昨日乾燥食を持ちました。"
    and game1016_motte_roundtrip_exact == "昨日救急袋を持って行ってきた。"
    and game1016_motte_roundtrip_standard == "昨日救急袋を持って行ってきた。"
    and game1016_motte_negative_exact == "昨日防寒帽を持ってこなかった。"
    and game1016_motte_negative_standard == "昨日防寒帽を持ってこなかった。"
    and game1016_motte_future_exact == "はい。明日非常灯を持ってくる予定。"
    and game1016_motte_future_standard == "はい。明日非常灯を持ってくる予定。"
    and game1016_correction_ack == "はい。"
    and game1016_correction_exact == "昨日仔山羊を連れて行ってこなかった。"
    and game1016_correction_standard == "昨日仔山羊を連れて行ってこなかった。"
)
print("game1016_transport_kanji_kuru_ok:", game1016_ok)

print("game761_ok:", game761_ok)
'''
assert s.count(marker)==1
s=s.replace(marker,insert,1)
old='''    "game1015_future_transport_dropwo_ok": game1015_ok,
'''
new='''    "game1015_future_transport_dropwo_ok": game1015_ok,
    "game1016_transport_kanji_kuru_ok": game1016_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture added')
