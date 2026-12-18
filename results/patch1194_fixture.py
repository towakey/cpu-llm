from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1193 temporal subordinate inversion。'''
new='''#1194 purpose subordinate inversion。`映画を見るために測時台に行った`のdestination無索引
# write-ack lying——purpose objectがkeyを盗む。#1193と同class、strip拡張でclosure。
import copy as _copy1194
game1194_saved_index = _copy1194.deepcopy(dict(srv.experience_index))
game1194_saved_knowledge = _copy1194.deepcopy(dict(srv.knowledge_index))
game1194_results = []
for game1194_w, game1194_key in (
    ("昨日映画を見るために測時台に行った", "測時台"),
    ("昨日本を読むために図書館に行った", "図書館"),
    ("昨日泳ぐために海に行った", "海"),
    ("昨日母のために働いた", "働き"),
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1194_w)
    game1194_results.append((sorted(k for k in srv.experience_index if not k.startswith("__")), list(srv.experience_index.get(game1194_key, []))))
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1194_saved_index)
srv.knowledge_index.update(game1194_saved_knowledge)
game1194_ok = all((
    game1194_results[0] == (["測時台"], ["昨日測時台に行った"]),
    game1194_results[1] == (["図書館"], ["昨日図書館に行った"]),
    game1194_results[2] == (["海"], ["昨日泳ぐために海に行った"]),
    game1194_results[3] == (["働き"], ["昨日母のために働いた"]),
))
print("game1194_purpose_subordinate_ok:", game1194_ok)

#1193 temporal subordinate inversion。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1193_temporal_subordinate_ok": game1193_ok,'''
new3='''    "game1194_purpose_subordinate_ok": game1194_ok,
    "game1193_temporal_subordinate_ok": game1193_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1194 inserted')
