from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''print("game1017_bakari_object_ok:", game1017_ok)

print("game761_ok:", game761_ok)
'''
insert='''print("game1017_bakari_object_ok:", game1017_ok)

#1018 godan te-ki polite normalization。`買って/読んで/書いて/泳いで+きました` は
# dictionary-final consonant が te-form から復元できないので casual core event へ畳む。
# 晴雨傘/防水布/古書/手順書/用水路/薄焼き煎餅は insertion 前 grep 0。
post("昨日晴雨傘を買ってきました")
game1018_katte_exact = post("昨日晴雨傘を買ってきましたか？")
game1018_katte_polite = post("昨日晴雨傘を買いましたか？")
game1018_katte_casual = post("昨日晴雨傘買った？")
game1018_katte_timeless = post("晴雨傘買った？")
game1018_correction_ack = post("いや、買わなかった")
game1018_correction_negative = post("昨日晴雨傘買わなかった？")
game1018_correction_positive = post("昨日晴雨傘買った？")
game1018_correction_state = srv.experience_index.get("晴雨傘") == ["昨日晴雨傘を買わなかった"]
post("昨日防水布買ってきました")
game1018_dropwo_exact = post("昨日防水布買ってきましたか？")
game1018_dropwo_base = post("昨日防水布買った？")
post("昨日古書を読んできました")
game1018_yonde_exact = post("昨日古書を読んできましたか？")
game1018_yonde_polite = post("昨日古書を読みましたか？")
game1018_yonde_casual = post("昨日古書読んだ？")
post("昨日手順書を書いてきました")
game1018_kaite_exact = post("昨日手順書を書いてきましたか？")
game1018_kaite_polite = post("昨日手順書を書きましたか？")
game1018_kaite_casual = post("昨日手順書書いた？")
post("昨日用水路を泳いできました")
game1018_ide_exact = post("昨日用水路を泳いできましたか？")
game1018_ide_polite = post("昨日用水路を泳ぎましたか？")
game1018_ide_casual_exact = post("昨日用水路を泳いできた？")
game1018_ide_casual = post("昨日用水路泳いだ？")
post("昨日薄焼き煎餅を食べてきました")
game1018_ichidan_exact = post("昨日薄焼き煎餅を食べてきましたか？")
game1018_ichidan_polite = post("昨日薄焼き煎餅を食べましたか？")
game1018_parse_ok = all((
    srv.normalize_event_text("昨日晴雨傘を買ってきました") == "昨日晴雨傘を買った",
    srv.normalize_event_text("昨日用水路を泳いできた") == "昨日用水路を泳いだ",
    srv.parse_event_write("昨日晴雨傘を買ってきました") == ("晴雨傘", "昨日晴雨傘を買った"),
    srv.parse_event_write("昨日防水布買ってきました") == ("防水布", "昨日防水布を買った"),
    srv.parse_event_write("昨日古書を読んできました") == ("古書", "昨日古書を読んだ"),
    srv.parse_event_write("昨日手順書を書いてきました") == ("手順書", "昨日手順書を書いた"),
    srv.parse_event_write("昨日用水路を泳いできました") == ("用水路", "昨日用水路を泳いだ"),
    srv.parse_event_write("昨日薄焼き煎餅を食べてきました") == ("薄焼き煎餅", "昨日薄焼き煎餅を食べました"),
    srv.parse_event_write("昨日星図を持ってきました") == ("星図", "昨日星図を持ちました"),
    srv.parse_event_write("昨日北坑道に入ってきました") == ("北坑道", "昨日北坑道に入りました"),
    srv.parse_event_write("昨日コンビニに行ってきました") == ("コンビニ", "昨日コンビニに行ってきました"),
))
game1018_ok = (
    game1018_parse_ok
    and game1018_correction_state
    and game1018_katte_exact == "昨日晴雨傘を買った。"
    and game1018_katte_polite == "昨日晴雨傘を買った。"
    and game1018_katte_casual == "昨日晴雨傘を買った。"
    and game1018_katte_timeless == "昨日晴雨傘を買った。"
    and game1018_correction_ack == "はい。"
    and game1018_correction_negative == "昨日晴雨傘を買わなかった。"
    and game1018_correction_positive == "昨日晴雨傘を買わなかった。"
    and game1018_dropwo_exact == "昨日防水布を買った。"
    and game1018_dropwo_base == "昨日防水布を買った。"
    and game1018_yonde_exact == "昨日古書を読んだ。"
    and game1018_yonde_polite == "昨日古書を読んだ。"
    and game1018_yonde_casual == "昨日古書を読んだ。"
    and game1018_kaite_exact == "昨日手順書を書いた。"
    and game1018_kaite_polite == "昨日手順書を書いた。"
    and game1018_kaite_casual == "昨日手順書を書いた。"
    and game1018_ide_exact == "昨日用水路を泳いだ。"
    and game1018_ide_polite == "昨日用水路を泳いだ。"
    and game1018_ide_casual_exact == "昨日用水路を泳いだ。"
    and game1018_ide_casual == "昨日用水路を泳いだ。"
    and game1018_ichidan_exact == "昨日薄焼き煎餅を食べました。"
    and game1018_ichidan_polite == "昨日薄焼き煎餅を食べました。"
)
print("game1018_godan_teki_polite_ok:", game1018_ok)

print("game761_ok:", game761_ok)
'''
assert s.count(marker)==1
s=s.replace(marker,insert,1)
old='''    "game1017_bakari_object_ok": game1017_ok,
'''
new='''    "game1017_bakari_object_ok": game1017_ok,
    "game1018_godan_teki_polite_ok": game1018_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture added')
