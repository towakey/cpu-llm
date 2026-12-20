from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1021 short potential positive coverage。`見れた`/`泳げた` の episodic achievement reading は
'''
entry='''#1022 length quantity unit coverage。`25メートル泳いだ` は unit gap で
# object `25メートルを泳いだ` corruption になっていた。length units を quantity として扱う。
import copy as _copy1022
game1022_saved_index = _copy1022.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
fallback1022 = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
post("昨日25メートル泳いだ")
game1022_swim_exact = post("昨日25メートル泳いだ？")
game1022_swim_m = post("昨日25m泳いだ？")
game1022_swim_bare = post("昨日泳いだ？")
game1022_swim_timeless = post("25メートル泳いだ？")
game1022_swim_wrong_time = post("一昨日25メートル泳いだ？")
game1022_swim_mismatch_echo = post("昨日100メートル泳いだ？")
game1022_swim_index = srv.experience_index.get("泳ぎ") == ["昨日25メートル泳いだ"]
srv.experience_index.clear()
post("昨日25メートル泳げた")
game1022_potential_exact = post("昨日25メートル泳げた？")
game1022_potential_plain = post("昨日25メートル泳いだ？")
game1022_potential_bare = post("昨日泳げた？")
srv.experience_index.clear()
post("昨日100センチ走った")
game1022_run_exact = post("昨日100センチ走った？")
game1022_run_cm = post("昨日100cm走った？")
game1022_run_bare = post("昨日走った？")
game1022_run_index = srv.experience_index.get("走り") == ["昨日100センチ走った"]
srv.experience_index.clear()
post("昨日2キロメートル歩いた")
game1022_walk_exact = post("昨日2キロメートル歩いた？")
game1022_walk_km = post("昨日2km歩いた？")
game1022_walk_bare = post("昨日歩いた？")
srv.experience_index.clear()
game1022_parse_ok = all((
    srv.parse_event_write("昨日25メートル泳いだ") == ("泳ぎ", "昨日25メートル泳いだ"),
    srv.parse_event_write("昨日25m泳いだ") == ("泳ぎ", "昨日25m泳いだ"),
    srv.parse_event_write("昨日25メートル泳げた") == ("泳ぎ", "昨日25メートル泳げた"),
    srv.parse_event_write("昨日100センチ走った") == ("走り", "昨日100センチ走った"),
    srv.parse_event_write("昨日100センチメートル走った") == ("走り", "昨日100センチメートル走った"),
    srv.parse_event_write("昨日100cm走った") == ("走り", "昨日100cm走った"),
    srv.parse_event_write("昨日2キロメートル歩いた") == ("歩き", "昨日2キロメートル歩いた"),
))
srv.experience_index.clear()
srv.experience_index.update(game1022_saved_index)
game1022_ok = (
    game1022_parse_ok
    and game1022_swim_index
    and game1022_run_index
    and game1022_swim_exact == "昨日25メートル泳いだ。"
    and game1022_swim_m == "昨日25メートル泳いだ。"
    and game1022_swim_bare == "昨日25メートル泳いだ。"
    and game1022_swim_timeless == "昨日25メートル泳いだ。"
    and game1022_swim_wrong_time == fallback1022
    and game1022_swim_mismatch_echo == "昨日25メートル泳いだ。"
    and game1022_potential_exact == "昨日25メートル泳げた。"
    and game1022_potential_plain == "昨日25メートル泳げた。"
    and game1022_potential_bare == "昨日25メートル泳げた。"
    and game1022_run_exact == "昨日100センチ走った。"
    and game1022_run_cm == "昨日100センチ走った。"
    and game1022_run_bare == "昨日100センチ走った。"
    and game1022_walk_exact == "昨日2キロメートル歩いた。"
    and game1022_walk_km == "昨日2キロメートル歩いた。"
    and game1022_walk_bare == "昨日2キロメートル歩いた。"
)
print("game1022_length_quantity_ok:", game1022_ok)

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
old='''    "game1021_short_potential_ok": game1021_ok,
'''
new='''    "game1022_length_quantity_ok": game1022_ok,
    "game1021_short_potential_ok": game1021_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture patched')
