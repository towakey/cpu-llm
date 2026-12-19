from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
fixture='''#1206 かけて duration conversion。`2時間かけて泳いだ`のhonest-None+
# `1時間かけて計測館に行った`のjunk key`かけて計測館`fusion corruption——
# duration-useかけるは時間量詞の後にのみ現れ、verb-use(眼鏡を)と構造判別可能。
import copy as _copy1206
game1206_saved_index = _copy1206.deepcopy(dict(srv.experience_index))
game1206_saved_knowledge = _copy1206.deepcopy(dict(srv.knowledge_index))
game1206_results = []
for game1206_w in (
    "昨日2時間かけて泳いだ",
    "昨日30分かけて歩いた",
    "昨日1時間かけて計測館に行った",
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1206_w)
    game1206_results.append({k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")})
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1206_saved_index)
srv.knowledge_index.update(game1206_saved_knowledge)
game1206_ok = all((
    game1206_results[0] == {"泳ぎ": ["昨日2時間泳いだ"]},
    game1206_results[1] == {"歩き": ["昨日30分歩いた"]},
    game1206_results[2] == {"計測館": ["昨日1時間計測館に行った"]},
))
print("game1206_kakete_duration_ok:", game1206_ok)

'''
marker='#1205 mimetic adverb steal batch。'
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
regmarker='    "game1205_mimetic_adverb_ok": game1205_ok,'
assert s.count(regmarker)==1
s=s.replace(regmarker,'    "game1206_kakete_duration_ok": game1206_ok,\n'+regmarker,1)
p.write_text(s)
print('fixture1206 inserted')
