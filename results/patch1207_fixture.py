from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
fixture='''#1207 concessive/cause adjunct fusion guard。`かかわらずを雨に泳いだ` nonsense/
# `雨のためを泳いだ` object insertion/`泳ぐよりを走った` comparative insertionのwrite-ack
# lying clusterをinput guardでhonest-None化——+`疲れて泳がなかった`の`疲れて泳` stem fusion
# corruptionはexistence guardのadjunct charset拡張([とで]→[とでて])でroot fixし正索引化。
import copy as _copy1207
game1207_saved_index = _copy1207.deepcopy(dict(srv.experience_index))
game1207_saved_knowledge = _copy1207.deepcopy(dict(srv.knowledge_index))
game1207_results = []
for game1207_w in (
    "昨日雨にもかかわらず泳いだ",
    "昨日風にも関わらず泳いだ",
    "昨日雨のため泳いだ",
    "昨日疲れて泳がなかった",
    "昨日忙しくて泳がなかった",
    "昨日泳ぐより走った",
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1207_w)
    game1207_results.append({k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")})
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1207_saved_index)
srv.knowledge_index.update(game1207_saved_knowledge)
game1207_ok = all((
    game1207_results[0] == {},
    game1207_results[1] == {},
    game1207_results[2] == {},
    game1207_results[3] == {"泳ぎ": ["昨日疲れて泳がなかった"]},
    game1207_results[4] == {"泳ぎ": ["昨日忙しくて泳がなかった"]},
    game1207_results[5] == {},
))
print("game1207_concessive_cause_fusion_ok:", game1207_ok)

'''
marker='#1206 かけて duration conversion。'
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
regmarker='    "game1206_kakete_duration_ok": game1206_ok,'
assert s.count(regmarker)==1
s=s.replace(regmarker,'    "game1207_concessive_cause_fusion_ok": game1207_ok,\n'+regmarker,1)
p.write_text(s)
print('fixture1207 inserted')
