from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1104 chain surface correction first-を split。'''
new='''#1105 object multi-tari second-listing indexing。たり/だり auxiliaryはte/でと同じclause connective
# ——connective regex未対応で`映画を見たり本を読んだりした`の本が無索引だったwrite-ack lying。
# single-listing(`見たりした`)は第二をを持たないため影響なし。映画/本/卵/牛乳は確立済み。
import copy as _copy1105
game1105_saved_index = _copy1105.deepcopy(dict(srv.experience_index))
game1105_saved_knowledge = _copy1105.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見たり本を読んだりした")
game1105_book = post("本の経験は？")
game1105_movie = post("映画の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見たりした")
game1105_single = srv.experience_index.get("映画")
game1105_junk = [k for k in srv.experience_index if k not in ("映画", "__order__", "__counts__", "__dates__", "__event_dates__")]
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1105_saved_index)
srv.knowledge_index.update(game1105_saved_knowledge)
game1105_ok = all((
    game1105_book == "昨日映画を見たり本を読んだりした。",
    game1105_movie == "昨日映画を見たり本を読んだりした。",
    game1105_single == ["昨日映画を見たりした"],
    game1105_junk == [],
))
print("game1105_multitari_indexing_ok:", game1105_ok)

#1104 chain surface correction first-を split。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1104_chain_correction_firstwo_ok": game1104_ok,'''
new3='''    "game1105_multitari_indexing_ok": game1105_ok,
    "game1104_chain_correction_firstwo_ok": game1104_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1105 inserted')
