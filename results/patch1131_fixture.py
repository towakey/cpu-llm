from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1130 pure time correction candidate scan。'''
new='''#1131 movement-chain cancellation recomposition。`計測館に行って映画を見た`+`いや、映画を見なかった`で
# movement clauseは`を`を持たずobject scanがclauseとして数えず(len<2)、全削除でmovement assertion
# 消失の同一data loss class(scan 29-C)。残りはmovement clause単独でte→past機械変換。計測館/映画/本は
# 確立済み。transfer-first chainはwrite側adjunct canonicalizeで既存composeと確認(fixtureには含めない)。
import copy as _copy1131
game1131_saved_index = _copy1131.deepcopy(dict(srv.experience_index))
game1131_saved_knowledge = _copy1131.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館に行って映画を見た")
game1131_cancel = post("いや、映画を見なかった")
game1131_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1131_recall = post("計測館の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1131_saved_index)
srv.knowledge_index.update(game1131_saved_knowledge)
game1131_ok = all((
    game1131_cancel == "はい。",
    game1131_keys == {"計測館": ["昨日計測館に行った"], "映画": ["昨日映画を見なかった"]},
    "昨日計測館に行った" in game1131_recall,
))
print("game1131_movement_chain_cancellation_recomposition_ok:", game1131_ok)

#1130 pure time correction candidate scan。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1130_pure_time_correction_candidate_scan_ok": game1130_ok,'''
new3='''    "game1131_movement_chain_cancellation_recomposition_ok": game1131_ok,
    "game1130_pure_time_correction_candidate_scan_ok": game1130_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1131 inserted')
