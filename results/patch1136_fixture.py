from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1135 adjunct correction candidate scan。'''
new='''#1136 quantity correction candidate scan。quantity訂正も同adjacency gap(scan 33-C)でpositive訂正系
# 最後の残件——cancellation後remainderへの`いや、2時間映画を見た`がack+timeless独立write化。same
# object+same bare action+different embedded quantity exactly-oneでaction segment内rewrite。count
# (回)はEVENT_COUNT_KEY metadataで除外。映画/本は確立済み。
import copy as _copy1136
game1136_saved_index = _copy1136.deepcopy(dict(srv.experience_index))
game1136_saved_knowledge = _copy1136.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日3時間映画を見て本を読んだ")
post("いや、本を読まなかった")
game1136_corr = post("いや、2時間映画を見た")
game1136_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1136_recall = post("映画の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1136_saved_index)
srv.knowledge_index.update(game1136_saved_knowledge)
game1136_ok = all((
    game1136_corr == "はい。",
    game1136_keys == {"映画": ["昨日映画を2時間見た"], "本": ["昨日本を読まなかった"]},
    "昨日映画を2時間見た" in game1136_recall,
))
print("game1136_quantity_correction_candidate_scan_ok:", game1136_ok)

#1135 adjunct correction candidate scan。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1135_adjunct_correction_candidate_scan_ok": game1135_ok,'''
new3='''    "game1136_quantity_correction_candidate_scan_ok": game1136_ok,
    "game1135_adjunct_correction_candidate_scan_ok": game1135_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1136 inserted')
