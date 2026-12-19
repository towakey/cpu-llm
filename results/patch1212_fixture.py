from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
fixture='''#1212 activity+ついで fusion guard。`散歩ついでにパンを買った`→canonical`パンを散歩買った`
# nonsense surface(ついでに drop+activity動詞融合の意味変更corruption)、`買い物ついでに寄った`→
# junk key`買い物ついで`——purpose/errand adjunctを表現するframe不在のためhonest-None化。
# bare`ついでに`(nounなし)は既存dropでtruthfulのためtime strip probeで保護。
import copy as _copy1212
game1212_saved_index = _copy1212.deepcopy(dict(srv.experience_index))
game1212_saved_knowledge = _copy1212.deepcopy(dict(srv.knowledge_index))
game1212_results = []
for game1212_w in (
    "昨日散歩ついでにパンを買った",
    "昨日買い物ついでに寄った",
    "昨日通勤ついでに寄った",
    "昨日出張ついでに観光した",
    "昨日ついでにパンを買った",
    "昨日パンを買った",
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1212_w)
    game1212_results.append({k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")})
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1212_saved_index)
srv.knowledge_index.update(game1212_saved_knowledge)
game1212_ok = all((
    game1212_results[0] == {},
    game1212_results[1] == {},
    game1212_results[2] == {},
    game1212_results[3] == {},
    game1212_results[4] == {"パン": ["昨日パンを買った"]},
    game1212_results[5] == {"パン": ["昨日パンを買った"]},
))
print("game1212_tsuide_fusion_guard_ok:", game1212_ok)

'''
marker='#1211 te-manner movement particle strip。'
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
regmarker='    "game1211_te_manner_movement_ok": game1211_ok,'
assert s.count(regmarker)==1
s=s.replace(regmarker,'    "game1212_tsuide_fusion_guard_ok": game1212_ok,\n'+regmarker,1)
p.write_text(s)
print('fixture1212 inserted')
