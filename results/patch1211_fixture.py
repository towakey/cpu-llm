from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
fixture='''#1211 te-manner movement particle strip。`歩いて学校に行った`/`走って計測館に行った`の
# junk key fusion(`歩いて学校`/`走って計測館`)——に/へ-marked movement frameにmanner slotがなく
# て-ending mannerがtopic融合するcorruption。casual ni-drop frameはfull manner list保持で
# canonicalにに再挿入するため、particle stripは意味保存round trip——past/future/negative全開通。
import copy as _copy1211
game1211_saved_index = _copy1211.deepcopy(dict(srv.experience_index))
game1211_saved_knowledge = _copy1211.deepcopy(dict(srv.knowledge_index))
game1211_results = []
for game1211_w in (
    "昨日歩いて学校に行った",
    "昨日走って計測館に行った",
    "昨日歩いて計測館に行かなかった",
    "明日歩いて学校に行く",
    "昨日歩いて行った",
    "昨日計測館に行った",
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1211_w)
    game1211_results.append({k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")})
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1211_saved_index)
srv.knowledge_index.update(game1211_saved_knowledge)
game1211_ok = all((
    game1211_results[0] == {"学校": ["昨日歩いて学校に行った"]},
    game1211_results[1] == {"計測館": ["昨日走って計測館に行った"]},
    game1211_results[2] == {"計測館": ["昨日歩いて計測館に行かなかった"]},
    game1211_results[3] == {"学校": ["明日歩いて学校に行く予定"]},
    game1211_results[4] == {"歩き": ["昨日歩いて行った"], "行き": ["昨日歩いて行った"]},
    game1211_results[5] == {"計測館": ["昨日計測館に行った"]},
))
print("game1211_te_manner_movement_ok:", game1211_ok)

'''
marker='#1210 relative-clause subject inversion guard。'
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
regmarker='    "game1210_relative_inversion_guard_ok": game1210_ok,'
assert s.count(regmarker)==1
s=s.replace(regmarker,'    "game1211_te_manner_movement_ok": game1211_ok,\n'+regmarker,1)
p.write_text(s)
print('fixture1211 inserted')
