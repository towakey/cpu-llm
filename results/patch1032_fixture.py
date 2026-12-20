from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
anchor='''#1031 objectless count+やった correction。`いや、5回やった` も bare-count correction。
'''
block='''#1032 time/adjunct objectless count correction。`いや、昨日5回やった`/`いや、祖母と5回した` は
# one live target の time/adjunct を confirm する evidence。substring ではなく exact adjunct で照合する。
# 算定票/測光館は insertion 前 grep 0。
import copy as _copy1032
game1032_saved_index = _copy1032.deepcopy(dict(srv.experience_index))
srv.experience_index.clear()
post("昨日祖母と3回走った")
game1032_adjunct_ack = post("いや、祖母と5回した")
game1032_adjunct_recall = post("走りの経験は？")
game1032_adjunct_state = srv.experience_index.get("走り") == ["昨日祖母と3回走った"] and srv.experience_index.get("__counts__", {}).get("昨日祖母と3回走った") == 5 and "5" not in srv.experience_index
srv.experience_index.clear()
post("昨日祖母と3回走った")
game1032_mismatch_ack = post("いや、母と5回した")
game1032_mismatch_recall = post("走りの経験は？")
game1032_mismatch_state = srv.experience_index.get("__counts__", {}).get("昨日祖母と3回走った") == 3 and "5" not in srv.experience_index
srv.experience_index.clear()
post("昨日3回走った")
game1032_time_ack = post("いや、昨日5回やった")
game1032_time_recall = post("走りの経験は？")
game1032_time_state = srv.experience_index.get("__counts__", {}).get("昨日3回走った") == 5 and "5" not in srv.experience_index
srv.experience_index.clear()
post("昨日3回走った")
game1032_wrong_time_ack = post("いや、一昨日5回やった")
game1032_wrong_time_recall = post("走りの経験は？")
game1032_wrong_time_state = srv.experience_index.get("__counts__", {}).get("昨日3回走った") == 3 and "5" not in srv.experience_index
srv.experience_index.clear()
post("昨日祖母と3回算定票を割った")
game1032_object_ack = post("いや、祖母と5回やりました")
game1032_object_recall = post("算定票の経験は？")
game1032_object_state = srv.experience_index.get("算定票") == ["昨日算定票を祖母と3回割った"] and srv.experience_index.get("__counts__", {}).get("昨日算定票を祖母と3回割った") == 5 and "5" not in srv.experience_index
srv.experience_index.clear()
post("昨日祖母と3回測光館に行った")
game1032_movement_ack = post("いや、祖母と5回した")
game1032_movement_recall = post("測光館の経験は？")
game1032_movement_state = srv.experience_index.get("測光館") == ["昨日祖母と3回測光館に行った"] and srv.experience_index.get("__counts__", {}).get("昨日祖母と3回測光館に行った") == 5 and "5" not in srv.experience_index
srv.experience_index.clear()
game1032_standalone_ack = post("昨日5回した")
game1032_standalone_state = not srv.experience_index
srv.experience_index.clear()
srv.experience_index.update(game1032_saved_index)
game1032_ok = (
    game1032_adjunct_state and game1032_mismatch_state and game1032_time_state and game1032_wrong_time_state
    and game1032_object_state and game1032_movement_state and game1032_standalone_state
    and game1032_adjunct_ack == "はい。" and game1032_adjunct_recall == "昨日祖母と5回走った。"
    and game1032_mismatch_ack.startswith("すみません") and game1032_mismatch_recall == "昨日祖母と3回走った。"
    and game1032_time_ack == "はい。" and game1032_time_recall == "昨日5回走った。"
    and game1032_wrong_time_ack.startswith("すみません") and game1032_wrong_time_recall == "昨日3回走った。"
    and game1032_object_ack == "はい。" and game1032_object_recall == "昨日算定票を祖母と5回割った。"
    and game1032_movement_ack == "はい。" and game1032_movement_recall == "昨日祖母と測光館に5回行った。"
    and game1032_standalone_ack.startswith("すみません")
)
print("game1032_time_adjunct_count_correction_ok:", game1032_ok)

'''
assert s.count(anchor)==1
s=s.replace(anchor,block+anchor,1)
old='''    "game1031_objectless_count_yaru_ok": game1031_ok,
'''
new='''    "game1032_time_adjunct_count_correction_ok": game1032_ok,
    "game1031_objectless_count_yaru_ok": game1031_ok,
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('fixture patched')
