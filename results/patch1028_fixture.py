from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
anchor='''#1027 objectless suru quantity correction。`いや、3時間した` は文脈では自然な訂正だが、
'''
block='''#1028 full-action occurrence-count correction。`いや、5回走った` は independent write ではなく
# 既存 count semantics への retune。surface は元のまま、count metadata が query rendering を正す。
# 計量暗記/絵皿/計測館は insertion 前 grep 0。
import copy as _copy1028
game1028_saved_index = _copy1028.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("昨日3回走った")
game1028_intrans_ack = post("いや、5回走った")
game1028_intrans_recall = post("走りの経験は？")
game1028_intrans_state = srv.experience_index.get("走り") == ["昨日3回走った"] and srv.experience_index.get("__counts__", {}).get("昨日3回走った") == 5
srv.experience_index.clear()
post("昨日走った")
game1028_implicit_ack = post("いや、5回走った")
game1028_implicit_recall = post("走りの経験は？")
game1028_implicit_state = srv.experience_index.get("__counts__", {}).get("昨日走った") == 5 and len(srv.experience_index.get("走り", [])) == 1
srv.experience_index.clear()
post("昨日友達と3回走った")
game1028_adjunct_ack = post("いや、5回走った")
game1028_adjunct_recall = post("走りの経験は？")
game1028_adjunct_state = srv.experience_index.get("__counts__", {}).get("昨日友達と3回走った") == 5 and len(srv.experience_index.get("走り", [])) == 1
srv.experience_index.clear()
post("昨日友達と3回走った")
game1028_adjunct_input_ack = post("いや、友達と5回走った")
game1028_adjunct_input_recall = post("走りの経験は？")
game1028_adjunct_input_state = srv.experience_index.get("__counts__", {}).get("昨日友達と3回走った") == 5 and len(srv.experience_index.get("走り", [])) == 1
srv.experience_index.clear()
post("昨日3回計量暗記した")
game1028_suru_ack = post("いや、5回計量暗記した")
game1028_suru_recall = post("計量暗記の経験は？")
game1028_suru_state = srv.experience_index.get("__counts__", {}).get("昨日3回計量暗記した") == 5 and len(srv.experience_index.get("計量暗記", [])) == 1
srv.experience_index.clear()
post("昨日3回絵皿を割った")
game1028_object_ack = post("いや、絵皿を5回割った")
game1028_object_recall = post("絵皿の経験は？")
game1028_object_state = srv.experience_index.get("__counts__", {}).get("昨日絵皿を3回割った") == 5 and len(srv.experience_index.get("絵皿", [])) == 1
srv.experience_index.clear()
post("昨日3回計測館に行った")
game1028_movement_ack = post("いや、5回行った")
game1028_movement_recall = post("計測館の経験は？")
game1028_movement_state = srv.experience_index.get("__counts__", {}).get("昨日3回計測館に行った") == 5 and len(srv.experience_index.get("計測館", [])) == 1
srv.experience_index.clear()
post("昨日3回計測館に行った")
game1028_movement_explicit_ack = post("いや、計測館に5回行った")
game1028_movement_explicit_recall = post("計測館の経験は？")
game1028_movement_explicit_state = srv.experience_index.get("__counts__", {}).get("昨日3回計測館に行った") == 5 and len(srv.experience_index.get("計測館", [])) == 1
srv.experience_index.clear()
post("昨日3回走った")
game1028_wrong_action_rejected = srv.parse_event_correction("いや、5回泳いだ") is None
game1028_wrong_time_rejected = srv.parse_event_correction("いや、一昨日5回走った") is None
game1028_parse_state = srv.experience_index.get("走り") == ["昨日3回走った"]
srv.experience_index.clear()
post("昨日3分間走った")
game1028_duration_target_rejected = srv.parse_event_correction("いや、5回走った") is None
srv.experience_index.clear()
post("昨日3回計測館に行った")
game1028_wrong_destination_rejected = srv.parse_event_correction("いや、観察小屋に5回行った") is None
game1028_parts_ok = all((
    srv.occurrence_count_event_parts("走り", "昨日3回走った") == ("intransitive", 3, True, "", "走った", ""),
    srv.occurrence_count_event_parts("走り", "昨日走った") == ("intransitive", 1, False, "", "走った", ""),
    srv.occurrence_count_event_parts("計量暗記", "昨日3回計量暗記した") == ("suru", 3, True, "", "した", ""),
    srv.occurrence_count_event_parts("絵皿", "昨日絵皿を3回割った") == ("object", 3, True, "", "割った", ""),
    srv.occurrence_count_event_parts("計測館", "昨日3回計測館に行った") == ("movement", 3, True, "", "行った", "に"),
    srv.occurrence_count_event_parts("走り", "昨日3分間走った") is None,
))
srv.experience_index.clear()
srv.experience_index.update(game1028_saved_index)
game1028_ok = (
    game1028_parts_ok
    and game1028_intrans_state and game1028_implicit_state and game1028_adjunct_state and game1028_adjunct_input_state
    and game1028_suru_state and game1028_object_state and game1028_movement_state and game1028_movement_explicit_state
    and game1028_wrong_action_rejected and game1028_wrong_time_rejected and game1028_parse_state
    and game1028_duration_target_rejected and game1028_wrong_destination_rejected
    and game1028_intrans_ack == "はい。" and game1028_intrans_recall == "昨日5回走った。"
    and game1028_implicit_ack == "はい。" and game1028_implicit_recall == "昨日5回走った。"
    and game1028_adjunct_ack == "はい。" and game1028_adjunct_recall == "昨日友達と5回走った。"
    and game1028_adjunct_input_ack == "はい。" and game1028_adjunct_input_recall == "昨日友達と5回走った。"
    and game1028_suru_ack == "はい。" and game1028_suru_recall == "昨日5回計量暗記した。"
    and game1028_object_ack == "はい。" and game1028_object_recall == "昨日絵皿を5回割った。"
    and game1028_movement_ack == "はい。" and game1028_movement_recall == "昨日計測館に5回行った。"
    and game1028_movement_explicit_ack == "はい。" and game1028_movement_explicit_recall == "昨日計測館に5回行った。"
)
print("game1028_count_full_correction_ok:", game1028_ok)

'''
assert s.count(anchor)==1
s=s.replace(anchor,block+anchor,1)
old='''    "game1027_suru_quantity_correction_ok": game1027_ok,
'''
new='''    "game1028_count_full_correction_ok": game1028_ok,
    "game1027_suru_quantity_correction_ok": game1027_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture inserted')
