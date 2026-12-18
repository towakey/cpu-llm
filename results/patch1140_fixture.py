from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1139 count+adjunct/time同時訂正。'''
new='''#1140 movement count+adjunct同時訂正+write-time count抽出。`昨日母と計測館に5回行った`のwriteで
# explicit_event_occurrence_countがleading-countのみ対応しadjunct-first surfaceのcount metadataが
# 1にdrop——count queryがcount無しre-renderを返すwrite-ack lying。movement prefix分解で抽出し、
# #1139のreplace armをmovement frameへ拡張。計測館/母/映画は確立済み。
import copy as _copy1140
game1140_saved_index = _copy1140.deepcopy(dict(srv.experience_index))
game1140_saved_knowledge = _copy1140.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母と計測館に5回行った")
game1140_write_counts = dict(srv.experience_index.get("__counts__", {}))
game1140_write_countq = post("何回計測館に行った？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日3回計測館に行った")
game1140_corr = post("いや、5回母と計測館に行った")
game1140_corr_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1140_corr_counts = dict(srv.experience_index.get("__counts__", {}))
game1140_corr_countq = post("何回計測館に行った？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日5回計測館に行った")
game1140_plain_counts = dict(srv.experience_index.get("__counts__", {}))
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1140_saved_index)
srv.knowledge_index.update(game1140_saved_knowledge)
game1140_ok = all((
    game1140_write_counts == {"昨日母と5回計測館に行った": 5},
    "5回" in game1140_write_countq,
    game1140_corr == "はい。",
    game1140_corr_keys == {"計測館": ["昨日母と5回計測館に行った"], "母": ["昨日母と5回計測館に行った"]},
    game1140_corr_counts == {"昨日母と5回計測館に行った": 5},
    "5回" in game1140_corr_countq,
    game1140_plain_counts == {"昨日5回計測館に行った": 5},
))
print("game1140_movement_count_adjunct_correction_ok:", game1140_ok)

#1139 count+adjunct/time同時訂正。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1139_count_adjunct_time_correction_ok": game1139_ok,'''
new3='''    "game1140_movement_count_adjunct_correction_ok": game1140_ok,
    "game1139_count_adjunct_time_correction_ok": game1139_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1140 inserted')
