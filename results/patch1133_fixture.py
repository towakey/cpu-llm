from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1132 chain quantity correction。'''
new='''#1133 chain quantity addition。`映画を見て本を読んだ`+`いや、3時間本を読んだ`でbare clauseへの量追加が
# ack+独立write化(scan 30-D)——#1132と同classのaddition方向。同machineryでbare clause検出しcanonical
# post-object位置へ挿入。映画/本は確立済み。
import copy as _copy1133
game1133_saved_index = _copy1133.deepcopy(dict(srv.experience_index))
game1133_saved_knowledge = _copy1133.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読んだ")
game1133_corr = post("いや、3時間本を読んだ")
game1133_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1133_saved_index)
srv.knowledge_index.update(game1133_saved_knowledge)
game1133_ok = all((
    game1133_corr == "はい。",
    game1133_keys == {"映画": ["昨日映画を見て本を3時間読んだ"], "本": ["昨日映画を見て本を3時間読んだ"]},
))
print("game1133_chain_quantity_addition_ok:", game1133_ok)

#1132 chain quantity correction。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1132_chain_quantity_correction_ok": game1132_ok,'''
new3='''    "game1133_chain_quantity_addition_ok": game1133_ok,
    "game1132_chain_quantity_correction_ok": game1132_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1133 inserted')
