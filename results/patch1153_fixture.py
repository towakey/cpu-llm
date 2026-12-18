from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1152 past-causal clause split。'''
new='''#1153 temporal-subordinate clause split。`見た時に`/`見ている間に`のmain clause吞み込み
# write-ack lying——multi-write splitで両句正索引、progressive subordinateはplain past変換
# (completive collapseと同nuance-loss contract)。映画/パン/寝/泳ぎ/疲れは確立済み。
import copy as _copy1153
game1153_saved_index = _copy1153.deepcopy(dict(srv.experience_index))
game1153_saved_knowledge = _copy1153.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見た時にパンを食べた")
game1153_a_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見ている間に寝た")
game1153_b_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日泳いでいる間に疲れた")
game1153_c_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1153_saved_index)
srv.knowledge_index.update(game1153_saved_knowledge)
game1153_ok = all((
    game1153_a_keys == {"映画": ["昨日映画を見た"], "パン": ["パンを食べた"]},
    game1153_b_keys == {"映画": ["昨日映画を見た"], "寝": ["寝た"]},
    game1153_c_keys == {"泳ぎ": ["昨日泳いだ"], "疲れ": ["疲れた"]},
))
print("game1153_temporal_subordinate_split_ok:", game1153_ok)

#1152 past-causal clause split。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1152_causal_clause_split_ok": game1152_ok,'''
new3='''    "game1153_temporal_subordinate_split_ok": game1153_ok,
    "game1152_causal_clause_split_ok": game1152_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1153 inserted')
