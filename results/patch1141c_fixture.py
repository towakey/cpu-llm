from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1140 movement count+adjunct同時訂正+write-time count抽出。'''
new='''#1141 chain count removal。`映画を3回見て本を読んだ`+`いや、映画を見た`でplain removal armが
# misparse融合action(`見て本を読んだ`)と比較して不通——bare restatementがtimeless duplicate write化。
# plain armと同じjustified broadening——restatementはclause countを1にretract(#1070をchain awareに)。
# 映画/本は確立済み。
import copy as _copy1141
game1141_saved_index = _copy1141.deepcopy(dict(srv.experience_index))
game1141_saved_knowledge = _copy1141.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を3回見て本を読んだ")
game1141_corr = post("いや、映画を見た")
game1141_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1141_counts = dict(srv.experience_index.get("__counts__", {}))
game1141_countq = post("何回映画を見た？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1141_saved_index)
srv.knowledge_index.update(game1141_saved_knowledge)
game1141_ok = all((
    game1141_corr == "はい。",
    game1141_keys == {"映画": ["昨日映画を3回見て本を読んだ"], "本": ["昨日映画を3回見て本を読んだ"]},
    game1141_counts == {"昨日映画を3回見て本を読んだ": 1},
    "3回" not in game1141_countq and "映画を見て本を読んだ" in game1141_countq,
))
print("game1141_chain_count_removal_ok:", game1141_ok)

#1140 movement count+adjunct同時訂正+write-time count抽出。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1140_movement_count_adjunct_correction_ok": game1140_ok,'''
new3='''    "game1141_chain_count_removal_ok": game1141_ok,
    "game1140_movement_count_adjunct_correction_ok": game1140_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1141 inserted')
