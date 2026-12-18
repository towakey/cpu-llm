from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1096 quantity+adjunct simultaneous correction。'''
new='''#1097 chain object correction。`昨日映画を見て本を読んだ`後の`いや、雑誌を読んだ`はchain surfaceが単一
# object/action pairにparseできずobject_replace不通でindependent write化し、撤回されたclauseが生存する
# correction-ack without effectだった(#1090 scan検出のdesign-level残件)。chain内で訂正actionを持つ
# clauseが一意のとき、そのclause内objectをsubstitution——non-final clauseはte-formで終端actionと
# 一致しないため一意性は自然に担保される。rewriteはevent_rewriteでcompound reindexに乗る。
# 映画/本/雑誌/計測館/短篇映画は確立済み。
import copy as _copy1097
game1097_saved_index = _copy1097.deepcopy(dict(srv.experience_index))
game1097_saved_knowledge = _copy1097.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読んだ")
game1097_corr = post("いや、雑誌を読んだ")
game1097_keys = srv.experience_index.get("雑誌") == ["昨日映画を見て雑誌を読んだ"] and "本" not in srv.experience_index
game1097_echo = post("昨日雑誌を読んだ？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館に行って映画を見た")
post("いや、短篇映画を見た")
game1097_movement = srv.experience_index.get("短篇映画") == ["昨日計測館に行って短篇映画を見た"]
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1097_saved_index)
srv.knowledge_index.update(game1097_saved_knowledge)
game1097_ok = all((
    game1097_keys, game1097_movement,
    game1097_echo == "昨日映画を見て雑誌を読んだ。",
    game1097_corr == "はい。",
))
print("game1097_chain_object_correction_ok:", game1097_ok)

#1096 quantity+adjunct simultaneous correction。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1096_qty_adjunct_correction_ok": game1096_ok,'''
new3='''    "game1097_chain_object_correction_ok": game1097_ok,
    "game1096_qty_adjunct_correction_ok": game1096_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1097 inserted')
