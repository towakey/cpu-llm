from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
fixture='''#1208 list-etc/until-clause/tsutsu fusion guard。`パンなどを食べた` insertion/
# `ぐまでパン` total nonsense/`泳ぎつつを走った` insertionのwrite-ack lying cluster。
import copy as _copy1208
game1208_saved_index = _copy1208.deepcopy(dict(srv.experience_index))
game1208_saved_knowledge = _copy1208.deepcopy(dict(srv.knowledge_index))
game1208_results = []
for game1208_w in (
    "昨日パンなど食べた",
    "昨日パン等食べた",
    "昨日泳ぐまでパンを食べた",
    "昨日泳ぎつつ走った",
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1208_w)
    game1208_results.append({k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")})
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1208_saved_index)
srv.knowledge_index.update(game1208_saved_knowledge)
game1208_ok = all((
    game1208_results[0] == {},
    game1208_results[1] == {},
    game1208_results[2] == {},
    game1208_results[3] == {},
))
print("game1208_listetc_until_tsutsu_ok:", game1208_ok)

'''
marker='#1207 concessive/cause adjunct fusion guard。'
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
regmarker='    "game1207_concessive_cause_fusion_ok": game1207_ok,'
assert s.count(regmarker)==1
s=s.replace(regmarker,'    "game1208_listetc_until_tsutsu_ok": game1208_ok,\n'+regmarker,1)
p.write_text(s)
print('fixture1208 inserted')
