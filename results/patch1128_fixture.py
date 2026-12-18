from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1127 tari cancellation recomposition。'''
new='''#1128 quantity-chain cancellation recomposition。quantity-led clause(`3時間本を読ん…`)のrecomposeで
# 2層corruption(scan 27-A): piece非canonical化で偽topic `3時間本` key、cancelled clause自体が
# quantity-ledだとobject captureにquantityが混入しhit検出missで全削除data loss。piece内canonical
# reorder(post-object位置)+hit比較時strip。映画/本/手紙は確立済み。
import copy as _copy1128
game1128_saved_index = _copy1128.deepcopy(dict(srv.experience_index))
game1128_saved_knowledge = _copy1128.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て3時間本を読んだ")
game1128_cancel = post("いや、映画を見なかった")
game1128_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て3時間本を読んで手紙を書いた")
game1128_mid = post("いや、本を読まなかった")
game1128_mid_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見たり3時間本を読んだりした")
game1128_tari = post("いや、本を読まなかった")
game1128_tari_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1128_saved_index)
srv.knowledge_index.update(game1128_saved_knowledge)
game1128_ok = all((
    game1128_cancel == "はい。",
    game1128_keys == {"本": ["昨日本を3時間読んだ"], "映画": ["昨日映画を見なかった"]},
    game1128_mid == "はい。",
    game1128_mid_keys == {"映画": ["昨日映画を見て手紙を書いた"], "手紙": ["昨日映画を見て手紙を書いた"], "本": ["昨日本を読まなかった"]},
    game1128_tari == "はい。",
    game1128_tari_keys == {"映画": ["昨日映画を見た"], "本": ["昨日本を読まなかった"]},
))
print("game1128_quantity_chain_cancellation_recomposition_ok:", game1128_ok)

#1127 tari cancellation recomposition。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1127_tari_cancellation_recomposition_ok": game1127_ok,'''
new3='''    "game1128_quantity_chain_cancellation_recomposition_ok": game1128_ok,
    "game1127_tari_cancellation_recomposition_ok": game1127_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1128 inserted')
