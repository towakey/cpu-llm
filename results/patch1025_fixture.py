from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
anchor='''#1024 negative length-quantity scope。`25メートル泳がなかった` は wrong-key/fake-object
'''
block='''#1025 negative length-quantity correction。negative quantity exact memory が開通したので、
# `いや、50メートル泳がなかった`/`いや、50メートルだけ` を surface replacement へ閉じる。
# polarity+quantity simultaneous correction も explicit user retraction として replacement。
import copy as _copy1025
game1025_saved_index = _copy1025.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
fallback1025 = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
post("昨日25メートル泳がなかった")
game1025_full_ack = post("いや、50メートル泳がなかった")
game1025_full_new = post("昨日50メートル泳がなかった？")
game1025_full_old = post("昨日25メートル泳がなかった？")
game1025_full_base = post("昨日泳がなかった？")
game1025_full_state = srv.experience_index.get("泳ぎ") == ["昨日50メートル泳がなかった"]
srv.experience_index.clear()
post("昨日25メートル泳がなかった")
game1025_bare_ack = post("いや、50メートルだけ")
game1025_bare_new = post("昨日50メートル泳がなかった？")
game1025_bare_state = srv.experience_index.get("泳ぎ") == ["昨日50メートル泳がなかった"]
srv.experience_index.clear()
post("昨日母と25メートル泳がなかった")
game1025_adjunct_ack = post("いや、50メートル泳がなかった")
game1025_adjunct_new = post("昨日母と50メートル泳がなかった？")
game1025_adjunct_without_companion = post("昨日50メートル泳がなかった？")
game1025_adjunct_state = srv.experience_index.get("泳ぎ") == ["昨日母と50メートル泳がなかった"]
srv.experience_index.clear()
post("昨日母と25メートル泳がなかった")
game1025_adjunct_mismatch_ack = post("いや、父と50メートル泳がなかった")
game1025_adjunct_mismatch_old = post("昨日母と25メートル泳がなかった？")
game1025_adjunct_mismatch_state = srv.experience_index.get("泳ぎ") == ["昨日母と25メートル泳がなかった"]
srv.experience_index.clear()
post("昨日25メートル泳がなかった")
game1025_wrong_action_ack = post("いや、50メートル走らなかった")
game1025_wrong_time_ack = post("いや、一昨日50メートル泳がなかった")
game1025_duration_ack = post("いや、3分間泳がなかった")
game1025_same_ack = post("いや、25メートル泳がなかった")
game1025_guards_old = post("昨日25メートル泳がなかった？")
game1025_guards_state = srv.experience_index.get("泳ぎ") == ["昨日25メートル泳がなかった"]
srv.experience_index.clear()
post("昨日25メートル泳がなかった")
game1025_pos_inverse_ack = post("いや、50メートル泳いだ")
game1025_pos_inverse_new = post("昨日50メートル泳いだ？")
game1025_pos_inverse_old = post("昨日25メートル泳がなかった？")
game1025_pos_inverse_state = srv.experience_index.get("泳ぎ") == ["昨日50メートル泳いだ"]
srv.experience_index.clear()
post("昨日25メートル泳いだ")
game1025_neg_inverse_ack = post("いや、50メートル泳がなかった")
game1025_neg_inverse_new = post("昨日50メートル泳がなかった？")
game1025_neg_inverse_old = post("昨日25メートル泳いだ？")
game1025_neg_inverse_state = srv.experience_index.get("泳ぎ") == ["昨日50メートル泳がなかった"]
srv.experience_index.clear()
post("昨日25m泳がなかった")
game1025_unit_ack = post("いや、50mだけ")
game1025_unit_new = post("昨日50メートル泳がなかった？")
game1025_unit_exact = post("昨日50m泳がなかった？")
game1025_unit_state = srv.experience_index.get("泳ぎ") == ["昨日50m泳がなかった"]
game1025_parse_ok = all((
    srv.negative_length_quantity_event_parts("泳ぎ", "昨日25メートル泳がなかった") is not None,
    srv.positive_length_quantity_event_parts("泳ぎ", "昨日25メートル泳いだ") is not None,
    srv.negative_length_quantity_event_parts("泳ぎ", "昨日25メートル泳いだ") is None,
    srv.positive_length_quantity_event_parts("泳ぎ", "昨日25メートル泳がなかった") is None,
    srv.negative_length_quantity_event_parts("泳ぎ", "昨日3分間泳がなかった") is None,
    srv.quantity_corrected_intransitive_event("昨日母と25メートル泳がなかった", "母と", "50メートル", "泳がなかった") == "昨日母と50メートル泳がなかった",
))
srv.experience_index.clear()
srv.experience_index.update(game1025_saved_index)
game1025_ok = (
    game1025_parse_ok
    and game1025_full_state
    and game1025_bare_state
    and game1025_adjunct_state
    and game1025_adjunct_mismatch_state
    and game1025_guards_state
    and game1025_pos_inverse_state
    and game1025_neg_inverse_state
    and game1025_unit_state
    and game1025_full_ack == "はい。"
    and game1025_full_new == "昨日50メートル泳がなかった。"
    and game1025_full_old == fallback1025
    and game1025_full_base == fallback1025
    and game1025_bare_ack == "はい。"
    and game1025_bare_new == "昨日50メートル泳がなかった。"
    and game1025_adjunct_ack == "はい。"
    and game1025_adjunct_new == "昨日母と50メートル泳がなかった。"
    and game1025_adjunct_without_companion == fallback1025
    and game1025_adjunct_mismatch_ack == fallback1025
    and game1025_adjunct_mismatch_old == "昨日母と25メートル泳がなかった。"
    and game1025_wrong_action_ack == fallback1025
    and game1025_wrong_time_ack == fallback1025
    and game1025_duration_ack == fallback1025
    and game1025_same_ack == fallback1025
    and game1025_guards_old == "昨日25メートル泳がなかった。"
    and game1025_pos_inverse_ack == "はい。"
    and game1025_pos_inverse_new == "昨日50メートル泳いだ。"
    and game1025_pos_inverse_old == fallback1025
    and game1025_neg_inverse_ack == "はい。"
    and game1025_neg_inverse_new == "昨日50メートル泳がなかった。"
    and game1025_neg_inverse_old == fallback1025
    and game1025_unit_ack == "はい。"
    and game1025_unit_new == "昨日50m泳がなかった。"
    and game1025_unit_exact == "昨日50m泳がなかった。"
)
print("game1025_negative_quantity_correction_ok:", game1025_ok)

'''
assert s.count(anchor)==1
s=s.replace(anchor,block+anchor,1)
old='''    "game1024_negative_quantity_scope_ok": game1024_ok,
'''
new='''    "game1025_negative_quantity_correction_ok": game1025_ok,
    "game1024_negative_quantity_scope_ok": game1024_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture inserted')
