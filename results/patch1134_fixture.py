from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1133 chain quantity addition。'''
new='''#1134 object correction candidate scan。object訂正もadjacency-gatedでcancellation後remainderへの
# 訂正がack+独立write化(scan 32-D)——#1130と同根のsystematic穴。inputがactionを完全指定、exactly-one
# positive event with same bare action+different objectは一意な証拠。cross-topic flat scan(訂正頻度低
# +bucket小でcost正当)。映画/本/雑誌は確立済み。
import copy as _copy1134
game1134_saved_index = _copy1134.deepcopy(dict(srv.experience_index))
game1134_saved_knowledge = _copy1134.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読んだ")
post("いや、本を読まなかった")
game1134_corr = post("いや、雑誌を見た")
game1134_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1134_recall = post("雑誌の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1134_saved_index)
srv.knowledge_index.update(game1134_saved_knowledge)
game1134_ok = all((
    game1134_corr == "はい。",
    game1134_keys == {"本": ["昨日本を読まなかった"], "雑誌": ["昨日雑誌を見た"]},
    "昨日雑誌を見た" in game1134_recall,
))
print("game1134_object_correction_candidate_scan_ok:", game1134_ok)

#1133 chain quantity addition。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1133_chain_quantity_addition_ok": game1133_ok,'''
new3='''    "game1134_object_correction_candidate_scan_ok": game1134_ok,
    "game1133_chain_quantity_addition_ok": game1133_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1134 inserted')
