from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1020 intransitive manner te-ki negative/future。`泳いでこなかった` は
'''
entry='''#1021 short potential positive coverage。`見れた`/`泳げた` の episodic achievement reading は
# #533 の potential-query contract と同じく plain event へ truthful entailment する。
# full られる/passive ambiguity と negative potential scope は開けない。
# 天体写真/観察記録は insertion 前 grep 0。
import copy as _copy1021
game1021_saved_index = _copy1021.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
fallback1021 = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
post("昨日天体写真見れた")
game1021_object_exact = post("昨日天体写真見れた？")
game1021_object_polite = post("昨日天体写真見れましたか？")
game1021_object_plain = post("昨日天体写真を見た？")
game1021_object_timeless = post("天体写真見れた？")
game1021_object_wrong_time = post("一昨日天体写真見れた？")
game1021_object_correction_ack = post("いや、見なかった")
game1021_object_correction_query = post("昨日天体写真を見た？")
game1021_object_correction_state = srv.experience_index.get("天体写真") == ["昨日天体写真を見なかった"]
srv.experience_index.clear()
post("昨日観察記録書けた")
game1021_kaketa_exact = post("昨日観察記録書けた？")
game1021_kaketa_plain = post("昨日観察記録書いた？")
srv.experience_index.clear()
post("昨日泳げた")
game1021_swim_exact = post("昨日泳げた？")
game1021_swim_polite = post("昨日泳げましたか？")
game1021_swim_plain = post("昨日泳いだ？")
game1021_swim_negative_query = post("昨日泳げなかった？")
game1021_swim_wrong_time = post("一昨日泳げた？")
game1021_swim_correction_ack = post("いや、泳がなかった")
game1021_swim_correction_query = post("昨日泳いだ？")
game1021_swim_correction_state = srv.experience_index.get("泳ぎ") == ["昨日泳がなかった"]
srv.experience_index.clear()
post("昨日3キロ泳げた")
game1021_quantity_exact = post("昨日3キロ泳げた？")
game1021_quantity_bare = post("昨日泳げた？")
game1021_quantity_plain = post("昨日3キロ泳いだ？")
srv.experience_index.clear()
post("昨日走れました")
game1021_run_exact = post("昨日走れましたか？")
game1021_run_casual = post("昨日走れた？")
game1021_run_plain = post("昨日走った？")
srv.experience_index.clear()
game1021_negative_write = post("昨日泳げなかった")
game1021_negative_state = srv.experience_index.get("泳ぎ") is None
game1021_parse_ok = all((
    srv.parse_event_write("昨日天体写真見れた") == ("天体写真", "昨日天体写真を見れた"),
    srv.parse_event_write("昨日天体写真見れました") == ("天体写真", "昨日天体写真を見れました"),
    srv.parse_event_write("昨日観察記録書けた") == ("観察記録", "昨日観察記録を書けた"),
    srv.parse_event_write("昨日泳げた") == ("泳ぎ", "昨日泳げた"),
    srv.parse_event_write("昨日3キロ泳げた") == ("泳ぎ", "昨日3キロ泳げた"),
    srv.parse_event_write("昨日走れました") == ("走り", "昨日走れました"),
    srv.parse_event_write("昨日泳げなかった") is None,
    srv.parse_event_write("昨日天体写真見れなかった") is None,
    srv.past_action_surface_match("泳いだ", "泳げた"),
    srv.past_action_surface_match("見た", "見れた"),
))
srv.experience_index.clear()
srv.experience_index.update(game1021_saved_index)
game1021_ok = (
    game1021_parse_ok
    and game1021_object_correction_state
    and game1021_swim_correction_state
    and game1021_negative_state
    and game1021_object_exact == "昨日天体写真を見れた。"
    and game1021_object_polite == "昨日天体写真を見れた。"
    and game1021_object_plain == "昨日天体写真を見れた。"
    and game1021_object_timeless == "昨日天体写真を見れた。"
    and game1021_object_wrong_time == fallback1021
    and game1021_object_correction_ack == "はい。"
    and game1021_object_correction_query == "昨日天体写真を見なかった。"
    and game1021_kaketa_exact == "昨日観察記録を書けた。"
    and game1021_kaketa_plain == "昨日観察記録を書けた。"
    and game1021_swim_exact == "昨日泳げた。"
    and game1021_swim_polite == "昨日泳げた。"
    and game1021_swim_plain == "昨日泳げた。"
    and game1021_swim_negative_query == fallback1021
    and game1021_swim_wrong_time == fallback1021
    and game1021_swim_correction_ack == "はい。"
    and game1021_swim_correction_query == "昨日泳がなかった。"
    and game1021_quantity_exact == "昨日3キロ泳げた。"
    and game1021_quantity_bare == "昨日3キロ泳げた。"
    and game1021_quantity_plain == "昨日3キロ泳げた。"
    and game1021_run_exact == "昨日走れました。"
    and game1021_run_casual == "昨日走れました。"
    and game1021_run_plain == "昨日走れました。"
    and game1021_negative_write == fallback1021
)
print("game1021_short_potential_ok:", game1021_ok)

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
old='''    "game1020_manner_teki_scope_ok": game1020_ok,
'''
new='''    "game1021_short_potential_ok": game1021_ok,
    "game1020_manner_teki_scope_ok": game1020_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture patched')
