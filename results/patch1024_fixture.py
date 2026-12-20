from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
anchor='''#1023 positive-to-positive intransitive quantity correction。同じ action/時間/ adjunct の
'''
block='''#1024 negative length-quantity scope。`25メートル泳がなかった` は wrong-key/fake-object
# corruption だった。exact negative として保存するが、quantity negative は narrow scope:
# bare/別量 query には広げず、同量 positive/negative query だけ contradiction/evidence に使う。
import copy as _copy1024
game1024_saved_index = _copy1024.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
fallback1024 = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
game1024_write = post("昨日25メートル泳がなかった")
game1024_exact = post("昨日25メートル泳がなかった？")
game1024_polite = post("昨日25メートル泳ぎませんでしたか？")
game1024_unit_variant = post("昨日25m泳がなかった？")
game1024_timeless = post("25メートル泳がなかった？")
game1024_wrong_time = post("一昨日25メートル泳がなかった？")
game1024_mismatch_negative = post("昨日50メートル泳がなかった？")
game1024_base_negative = post("昨日泳がなかった？")
game1024_base_positive = post("昨日泳いだ？")
game1024_same_positive = post("昨日25メートル泳いだ？")
game1024_mismatch_positive = post("昨日50メートル泳いだ？")
game1024_state = srv.experience_index.get("泳ぎ") == ["昨日25メートル泳がなかった"]
game1024_correction_ack = post("いや、25メートル泳いだ")
game1024_correction_positive = post("昨日25メートル泳いだ？")
game1024_correction_negative_echo = post("昨日25メートル泳がなかった？")
game1024_correction_state = srv.experience_index.get("泳ぎ") == ["昨日25メートル泳いだ"]
srv.experience_index.clear()
game1024_run_write = post("昨日2キロ走らなかった")
game1024_run_exact = post("昨日2キロ走らなかった？")
game1024_run_unit_variant = post("昨日2km走らなかった？")
game1024_run_base_negative = post("昨日走らなかった？")
game1024_run_base_positive = post("昨日走った？")
game1024_run_state = srv.experience_index.get("走り") == ["昨日2キロ走らなかった"]
srv.experience_index.clear()
game1024_adjunct_write = post("昨日母と25メートル泳がなかった")
game1024_adjunct_exact = post("昨日母と25メートル泳がなかった？")
game1024_adjunct_without_companion = post("昨日25メートル泳がなかった？")
game1024_adjunct_quantityless = post("昨日母と泳がなかった？")
game1024_adjunct_state = srv.experience_index.get("泳ぎ") == ["昨日母と25メートル泳がなかった"]
srv.experience_index.clear()
game1024_duration_write = post("昨日3分間泳がなかった")
game1024_potential_write = post("昨日25メートル泳げなかった")
game1024_parse_ok = all((
    srv.parse_event_write("昨日25メートル泳がなかった") == ("泳ぎ", "昨日25メートル泳がなかった"),
    srv.parse_event_write("昨日25メートル泳ぎませんでした") == ("泳ぎ", "昨日25メートル泳ぎませんでした"),
    srv.parse_event_write("昨日2キロ走らなかった") == ("走り", "昨日2キロ走らなかった"),
    srv.parse_event_write("昨日母と25メートル泳がなかった") == ("泳ぎ", "昨日母と25メートル泳がなかった"),
    srv.parse_event_write("昨日3分間泳がなかった") is None,
    srv.parse_event_write("昨日25メートル泳げなかった") is None,
    srv.length_quantity_scope_key("25メートル") == srv.length_quantity_scope_key("25m"),
    srv.length_quantity_scope_key("2キロ") == srv.length_quantity_scope_key("2km"),
    not srv.casual_positive_query_event_match("泳ぎ", "昨日泳いだ", "昨日25メートル泳がなかった", True),
    srv.casual_positive_query_event_match("泳ぎ", "昨日25メートル泳いだ", "昨日25メートル泳がなかった", True),
    not srv.casual_positive_query_event_match("泳ぎ", "昨日50メートル泳いだ", "昨日25メートル泳がなかった", True),
    not srv.negative_casual_query_event_match("泳ぎ", "昨日泳がなかった", "昨日25メートル泳がなかった", True),
    srv.negative_casual_query_event_match("泳ぎ", "昨日25メートル泳がなかった", "昨日25メートル泳がなかった", True),
    srv.negative_casual_query_event_match("泳ぎ", "昨日25m泳がなかった", "昨日25メートル泳がなかった", True),
))
srv.experience_index.clear()
srv.experience_index.update(game1024_saved_index)
game1024_ok = (
    game1024_parse_ok
    and game1024_state
    and game1024_correction_state
    and game1024_run_state
    and game1024_adjunct_state
    and game1024_write == "はい。"
    and game1024_exact == "昨日25メートル泳がなかった。"
    and game1024_polite == "昨日25メートル泳がなかった。"
    and game1024_unit_variant == "昨日25メートル泳がなかった。"
    and game1024_timeless == "昨日25メートル泳がなかった。"
    and game1024_wrong_time == fallback1024
    and game1024_mismatch_negative == fallback1024
    and game1024_base_negative == fallback1024
    and game1024_base_positive == fallback1024
    and game1024_same_positive == "昨日25メートル泳がなかった。"
    and game1024_mismatch_positive == fallback1024
    and game1024_correction_ack == "はい。"
    and game1024_correction_positive == "昨日25メートル泳いだ。"
    and game1024_correction_negative_echo == "昨日25メートル泳いだ。"
    and game1024_run_write == "はい。"
    and game1024_run_exact == "昨日2キロ走らなかった。"
    and game1024_run_unit_variant == "昨日2キロ走らなかった。"
    and game1024_run_base_negative == fallback1024
    and game1024_run_base_positive == fallback1024
    and game1024_adjunct_write == "はい。"
    and game1024_adjunct_exact == "昨日母と25メートル泳がなかった。"
    and game1024_adjunct_without_companion == fallback1024
    and game1024_adjunct_quantityless == fallback1024
    and game1024_duration_write == fallback1024
    and game1024_potential_write == fallback1024
)
print("game1024_negative_quantity_scope_ok:", game1024_ok)

'''
assert s.count(anchor)==1
s=s.replace(anchor,block+anchor,1)
# result key
old='''    "game1023_quantity_correction_ok": game1023_ok,
'''
new='''    "game1024_negative_quantity_scope_ok": game1024_ok,
    "game1023_quantity_correction_ok": game1023_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture inserted')
