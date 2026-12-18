from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1192 counter list unification。'''
new='''#1193 temporal subordinate inversion。`映画を見る前にパンを食べた`のmain clause無索引
# write-ack lying——subordinate object keying inversion。stripでmain clause event化。
import copy as _copy1193
game1193_saved_index = _copy1193.deepcopy(dict(srv.experience_index))
game1193_saved_knowledge = _copy1193.deepcopy(dict(srv.knowledge_index))
game1193_results = []
for game1193_w, game1193_key in (
    ("昨日映画を見る前にパンを食べた", "パン"),
    ("映画を見ているうちに寝た", "寝"),
    ("映画を見た後でパンを食べた", "パン"),
    ("ご飯を食べる前に手を洗った", "手"),
    ("寝る前に本を読んだ", "本"),
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1193_w)
    game1193_results.append(list(srv.experience_index.get(game1193_key, [])))
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1193_saved_index)
srv.knowledge_index.update(game1193_saved_knowledge)
game1193_ok = all((
    game1193_results[0] == ["昨日パンを食べた"],
    game1193_results[1] == ["寝た"],
    game1193_results[2] == ["パンを食べた"],
    game1193_results[3] == ["手を洗った"],
    game1193_results[4] == ["本を寝る前に読んだ"],
))
print("game1193_temporal_subordinate_ok:", game1193_ok)

#1192 counter list unification。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1192_counter_unification_ok": game1192_ok,'''
new3='''    "game1193_temporal_subordinate_ok": game1193_ok,
    "game1192_counter_unification_ok": game1192_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1193 inserted')
