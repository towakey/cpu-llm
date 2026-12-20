from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
anchor='''#1025 negative length-quantity correction。negative quantity exact memory が開通したので、
'''
block='''#1026 object full-action quantity correction。`2メートル買った`→`いや、3メートル買った` が
# objectless independent write になる write-ack lying だった。discourse target を conservative replacement。
# 補修用紐/結束紐/補強テープは insertion 前 grep 0。
import copy as _copy1026
game1026_saved_index = _copy1026.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
fallback1026 = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
post("昨日補修用紐を2メートル買った")
game1026_full_ack = post("いや、3メートル買った")
game1026_full_new = post("昨日補修用紐を3メートル買った？")
game1026_full_old = post("昨日補修用紐を2メートル買った？")
game1026_full_state = srv.experience_index.get("補修用紐") == ["昨日補修用紐を3メートル買った"] and "買い" not in srv.experience_index
srv.experience_index.clear()
post("昨日補修用紐を2メートル買った")
game1026_explicit_ack = post("いや、補修用紐を3メートル買った")
game1026_explicit_new = post("昨日補修用紐を3メートル買った？")
game1026_explicit_old = post("昨日補修用紐を2メートル買った？")
game1026_explicit_state = srv.experience_index.get("補修用紐") == ["昨日補修用紐を3メートル買った"]
srv.experience_index.clear()
post("昨日補強テープを母と2メートル買った")
game1026_adjunct_ack = post("いや、3メートル買った")
game1026_adjunct_new = post("昨日補強テープを母と3メートル買った？")
game1026_adjunct_state = srv.experience_index.get("補強テープ") == ["昨日補強テープを母と3メートル買った"]
srv.experience_index.clear()
post("昨日補強テープを母と2メートル買った")
game1026_adjunct_input_ack = post("いや、母と3メートル買った")
game1026_adjunct_input_new = post("昨日補強テープを母と3メートル買った？")
game1026_adjunct_input_state = srv.experience_index.get("補強テープ") == ["昨日補強テープを母と3メートル買った"]
srv.experience_index.clear()
post("昨日結束紐を2個買った")
game1026_counter_ack = post("いや、結束紐を3個買った")
game1026_counter_new = post("昨日結束紐を3個買った？")
game1026_counter_old = post("昨日結束紐を2個買った？")
game1026_counter_state = srv.experience_index.get("結束紐") == ["昨日結束紐を3個買った"]
srv.experience_index.clear()
post("昨日補修用紐を2メートル買った")
game1026_wrong_action_ack = post("いや、3メートル売った")
game1026_wrong_action_old = post("昨日補修用紐を2メートル買った？")
game1026_wrong_action_state = srv.experience_index.get("補修用紐") == ["昨日補修用紐を2メートル買った"]
game1026_parse_ok = all((
    srv.parse_event_write("3メートル買った") == ("買い", "3メートル買った"),
    srv.parse_event_write("補修用紐を3メートル買った") == ("補修用紐", "補修用紐を3メートル買った"),
    srv.object_event_action_parts("補修用紐", "昨日補修用紐を2メートル買った") == ("", "2メートル買った"),
    srv.duration_replaced_event_text("補修用紐", "昨日補修用紐を2メートル買った", "3メートル") == "昨日補修用紐を3メートル買った",
    srv.duration_replaced_event_text("補強テープ", "昨日補強テープを母と2メートル買った", "3メートル") == "昨日補強テープを母と3メートル買った",
))
srv.experience_index.clear()
srv.experience_index.update(game1026_saved_index)
game1026_ok = (
    game1026_parse_ok
    and game1026_full_state
    and game1026_explicit_state
    and game1026_adjunct_state
    and game1026_adjunct_input_state
    and game1026_counter_state
    and game1026_wrong_action_state
    and game1026_full_ack == "はい。"
    and game1026_full_new == "昨日補修用紐を3メートル買った。"
    and game1026_full_old == fallback1026
    and game1026_explicit_ack == "はい。"
    and game1026_explicit_new == "昨日補修用紐を3メートル買った。"
    and game1026_explicit_old == fallback1026
    and game1026_adjunct_ack == "はい。"
    and game1026_adjunct_new == "昨日補強テープを母と3メートル買った。"
    and game1026_adjunct_input_ack == "はい。"
    and game1026_adjunct_input_new == "昨日補強テープを母と3メートル買った。"
    and game1026_counter_ack == "はい。"
    and game1026_counter_new == "昨日結束紐を3個買った。"
    and game1026_counter_old == fallback1026
    and game1026_wrong_action_ack == fallback1026
    and game1026_wrong_action_old == "昨日補修用紐を2メートル買った。"
)
print("game1026_object_quantity_correction_ok:", game1026_ok)

'''
assert s.count(anchor)==1
s=s.replace(anchor,block+anchor,1)
old='''    "game1025_negative_quantity_correction_ok": game1025_ok,
'''
new='''    "game1026_object_quantity_correction_ok": game1026_ok,
    "game1025_negative_quantity_correction_ok": game1025_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture inserted')
