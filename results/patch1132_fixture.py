from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1131 movement-chain cancellation recomposition。'''
new='''#1132 chain quantity correction。`映画を見て3時間本を読んだ`+`いや、2時間本を読んだ`でobject不変のため
# object訂正arm不発、ack+独立write化でchain生存のcorrection-ack without effect(scan 29-A)——
# chain space最後のcorrection-integrity gap。same-object+same-stem+exactly-one-clause+quantity差で
# clause内rewrite(canonical post-object位置へ統一)。同量restatementはnoop。映画/本/手紙は確立済み。
import copy as _copy1132
game1132_saved_index = _copy1132.deepcopy(dict(srv.experience_index))
game1132_saved_knowledge = _copy1132.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て3時間本を読んだ")
game1132_corr = post("いや、2時間本を読んだ")
game1132_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て3時間本を読んで手紙を書いた")
game1132_mid = post("いや、2時間本を読んだ")
game1132_mid_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1132_saved_index)
srv.knowledge_index.update(game1132_saved_knowledge)
game1132_ok = all((
    game1132_corr == "はい。",
    game1132_keys == {"映画": ["昨日映画を見て本を2時間読んだ"], "本": ["昨日映画を見て本を2時間読んだ"]},
    game1132_mid == "はい。",
    game1132_mid_keys == {"映画": ["昨日映画を見て本を2時間読んで手紙を書いた"], "本": ["昨日映画を見て本を2時間読んで手紙を書いた"], "手紙": ["昨日映画を見て本を2時間読んで手紙を書いた"]},
))
print("game1132_chain_quantity_correction_ok:", game1132_ok)

#1131 movement-chain cancellation recomposition。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1131_movement_chain_cancellation_recomposition_ok": game1131_ok,'''
new3='''    "game1132_chain_quantity_correction_ok": game1132_ok,
    "game1131_movement_chain_cancellation_recomposition_ok": game1131_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1132 inserted')
