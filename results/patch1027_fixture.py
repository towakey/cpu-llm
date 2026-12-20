from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
anchor='''#1026 object full-action quantity correction。`2メートル買った`→`いや、3メートル買った` が
'''
block='''#1027 objectless suru quantity correction。`いや、3時間した` は文脈では自然な訂正だが、
# standalone では activity topic がなく duration pseudo-topic corruption になる。訂正時だけ conservative replacement。
# 配線確認/点検作業は insertion 前 grep 0。
import copy as _copy1027
game1027_saved_index = _copy1027.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
fallback1027 = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
post("昨日配線確認を2時間した")
game1027_full_ack = post("いや、3時間した")
game1027_full_new = post("昨日配線確認を3時間した？")
game1027_full_old = post("昨日配線確認を2時間した？")
game1027_full_state = srv.experience_index.get("配線確認") == ["昨日配線確認を3時間した"] and "3時間" not in srv.experience_index
srv.experience_index.clear()
post("昨日配線確認を2時間しました")
game1027_polite_ack = post("いや、3時間しました")
game1027_polite_new = post("昨日配線確認を3時間しました？")
game1027_polite_state = srv.experience_index.get("配線確認") == ["昨日配線確認を3時間しました"] and "3時間" not in srv.experience_index
srv.experience_index.clear()
post("昨日配線確認を2時間した")
game1027_time_ack = post("いや、昨日3時間した")
game1027_time_new = post("昨日配線確認を3時間した？")
game1027_time_state = srv.experience_index.get("配線確認") == ["昨日配線確認を3時間した"]
srv.experience_index.clear()
post("昨日点検作業を母と2時間した")
game1027_adjunct_ack = post("いや、3時間した")
game1027_adjunct_new = post("昨日点検作業を母と3時間した？")
game1027_adjunct_state = srv.experience_index.get("点検作業") == ["昨日点検作業を母と3時間した"]
srv.experience_index.clear()
post("昨日点検作業を母と2時間した")
game1027_adjunct_input_ack = post("いや、母と3時間した")
game1027_adjunct_input_new = post("昨日点検作業を母と3時間した？")
game1027_adjunct_input_state = srv.experience_index.get("点検作業") == ["昨日点検作業を母と3時間した"]
srv.experience_index.clear()
post("昨日点検作業を母と2時間した")
game1027_adjunct_mismatch_ack = post("いや、父と3時間した")
game1027_adjunct_mismatch_old = post("昨日点検作業を母と2時間した？")
game1027_adjunct_mismatch_state = srv.experience_index.get("点検作業") == ["昨日点検作業を母と2時間した"] and "3時間" not in srv.experience_index
srv.experience_index.clear()
post("昨日配線確認を2時間した")
game1027_wrong_time_ack = post("いや、一昨日3時間した")
game1027_wrong_time_old = post("昨日配線確認を2時間した？")
game1027_wrong_time_state = srv.experience_index.get("配線確認") == ["昨日配線確認を2時間した"] and "3時間" not in srv.experience_index
srv.experience_index.clear()
post("昨日配線確認を2時間した")
game1027_same_ack = post("いや、2時間した")
game1027_same_old = post("昨日配線確認を2時間した？")
game1027_same_state = srv.experience_index.get("配線確認") == ["昨日配線確認を2時間した"] and "2時間" not in srv.experience_index
srv.experience_index.clear()
game1027_standalone_ack = post("昨日3時間した")
game1027_standalone_state = not srv.experience_index
game1027_parse_ok = all((
    srv.parse_event_write("3時間した") is None,
    srv.parse_event_write("昨日3時間した") is None,
    srv.parse_event_write("母と3時間した") is None,
    srv.parse_event_write("昨日配線確認を2時間した") == ("配線確認", "昨日配線確認を2時間した"),
    srv.object_event_action_parts("配線確認", "昨日配線確認を2時間した") == ("", "2時間した"),
    srv.duration_replaced_event_text("配線確認", "昨日配線確認を2時間した", "3時間") == "昨日配線確認を3時間した",
))
srv.experience_index.clear()
srv.experience_index.update(game1027_saved_index)
game1027_ok = (
    game1027_parse_ok
    and game1027_full_state
    and game1027_polite_state
    and game1027_time_state
    and game1027_adjunct_state
    and game1027_adjunct_input_state
    and game1027_adjunct_mismatch_state
    and game1027_wrong_time_state
    and game1027_same_state
    and game1027_standalone_state
    and game1027_full_ack == "はい。"
    and game1027_full_new == "昨日配線確認を3時間した。"
    and game1027_full_old == fallback1027
    and game1027_polite_ack == "はい。"
    and game1027_polite_new == "昨日配線確認を3時間しました。"
    and game1027_time_ack == "はい。"
    and game1027_time_new == "昨日配線確認を3時間した。"
    and game1027_adjunct_ack == "はい。"
    and game1027_adjunct_new == "昨日点検作業を母と3時間した。"
    and game1027_adjunct_input_ack == "はい。"
    and game1027_adjunct_input_new == "昨日点検作業を母と3時間した。"
    and game1027_adjunct_mismatch_ack == fallback1027
    and game1027_adjunct_mismatch_old == "昨日点検作業を母と2時間した。"
    and game1027_wrong_time_ack == fallback1027
    and game1027_wrong_time_old == "昨日配線確認を2時間した。"
    and game1027_same_ack == fallback1027
    and game1027_same_old == "昨日配線確認を2時間した。"
    and game1027_standalone_ack == fallback1027
)
print("game1027_suru_quantity_correction_ok:", game1027_ok)

'''
assert s.count(anchor)==1
s=s.replace(anchor,block+anchor,1)
old='''    "game1026_object_quantity_correction_ok": game1026_ok,
'''
new='''    "game1027_suru_quantity_correction_ok": game1027_ok,
    "game1026_object_quantity_correction_ok": game1026_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture inserted')
