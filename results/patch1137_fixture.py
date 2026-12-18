from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1136 quantity correction candidate scan。'''
new='''#1137 mixed-polarity chain inverse guard。`映画を見て本を読まなかった`+`いや、映画を見た`でfragment
# leniencyがpositive clauseにmatchしinverse "訂正"がchain全体削除——negative clause assertion消失の
# data loss(scan 35-C)。inverseはfinal clause object==input objectの時のみtruthful。併せてpositive
# clause restatementのnoop化(negative-ended fragment/zuniは除外)。映画/本は確立済み。
import copy as _copy1137
game1137_saved_index = _copy1137.deepcopy(dict(srv.experience_index))
game1137_saved_knowledge = _copy1137.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読まなかった")
game1137_restate = post("いや、映画を見た")
game1137_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読まなかった")
game1137_inv = post("いや、本を読んだ")
game1137_inv_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1137_saved_index)
srv.knowledge_index.update(game1137_saved_knowledge)
game1137_ok = all((
    game1137_restate == "はい。",
    game1137_keys == {"映画": ["昨日映画を見て本を読まなかった"], "本": ["昨日映画を見て本を読まなかった"]},
    game1137_inv == "はい。",
    game1137_inv_keys == {"映画": ["昨日映画を見て本を読んだ"], "本": ["昨日映画を見て本を読んだ"]},
))
print("game1137_mixed_polarity_chain_inverse_guard_ok:", game1137_ok)

#1136 quantity correction candidate scan。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1136_quantity_correction_candidate_scan_ok": game1136_ok,'''
new3='''    "game1137_mixed_polarity_chain_inverse_guard_ok": game1137_ok,
    "game1136_quantity_correction_candidate_scan_ok": game1136_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1137 inserted')
