from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1128 quantity-chain cancellation recomposition。'''
new='''#1129 adjunct-clause cancellation recomposition。`映画を見て母と本を読んだ`+`いや、映画を見なかった`で
# 2層(scan 27-E): adjunct-final particle(と/に/へ)preceded objectはclause start検出されずrecompose不能、
# 加えてmulti-を chain surfaceがobject_event_action_partsにmisparseされ(adjunct`見て母と`+action`本を読んだ`)
# single-event比較がfragment fallback到達前にreject。walkback(span連結)+chain bypass(pairing)で両方修正。
# 映画/本/母は確立済み。
import copy as _copy1129
game1129_saved_index = _copy1129.deepcopy(dict(srv.experience_index))
game1129_saved_knowledge = _copy1129.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て母と本を読んだ")
game1129_cancel = post("いや、映画を見なかった")
game1129_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1129_recall = post("本の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て母と本を読んで手紙を書いた")
game1129_mid = post("いや、本を読まなかった")
game1129_mid_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1129_saved_index)
srv.knowledge_index.update(game1129_saved_knowledge)
game1129_ok = all((
    game1129_cancel == "はい。",
    game1129_keys == {"母": ["昨日母と本を読んだ"], "本": ["昨日母と本を読んだ"], "映画": ["昨日映画を見なかった"]},
    "昨日母と本を読んだ" in game1129_recall,
    game1129_mid == "はい。",
    game1129_mid_keys == {"映画": ["昨日映画を見て手紙を書いた"], "手紙": ["昨日映画を見て手紙を書いた"], "本": ["昨日本を読まなかった"]},
))
print("game1129_adjunct_clause_cancellation_recomposition_ok:", game1129_ok)

#1128 quantity-chain cancellation recomposition。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1128_quantity_chain_cancellation_recomposition_ok": game1128_ok,'''
new3='''    "game1129_adjunct_clause_cancellation_recomposition_ok": game1129_ok,
    "game1128_quantity_chain_cancellation_recomposition_ok": game1128_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1129 inserted')
