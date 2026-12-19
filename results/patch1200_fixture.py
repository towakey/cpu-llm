from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
fixture='''#1200 composite/decimal duration。`1時間45分`のdigit-split corruption(`45分1時間見た`/
# `3を2時間泳いだ`)——minute conversionは意味保存算術でcorrection機構に無償compose。
# `.5時間`は時間半に正確変換、他decimal(`2.3時間`)はhonest-None。
import copy as _copy1200
game1200_saved_index = _copy1200.deepcopy(dict(srv.experience_index))
game1200_saved_knowledge = _copy1200.deepcopy(dict(srv.knowledge_index))
game1200_results = []
for game1200_w in (
    "昨日1時間45分泳いだ",
    "昨日1時間45分映画を見た",
    "昨日2.5時間泳いだ",
    "昨日2.3時間泳いだ",
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1200_w)
    game1200_results.append({k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")})
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1200_saved_index)
srv.knowledge_index.update(game1200_saved_knowledge)
game1200_ok = all((
    game1200_results[0] == {"泳ぎ": ["昨日105分泳いだ"]},
    game1200_results[1] == {"映画": ["昨日映画を105分見た"]},
    game1200_results[2] == {"泳ぎ": ["昨日2時間半泳いだ"]},
    game1200_results[3] == {},
))
print("game1200_composite_decimal_duration_ok:", game1200_ok)

'''
marker='#1199 manner/degree adverb steal。'
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
regmarker='    "game1199_manner_adverb_ok": game1199_ok,'
assert s.count(regmarker)==1
s=s.replace(regmarker,'    "game1200_composite_decimal_duration_ok": game1200_ok,\n'+regmarker,1)
p.write_text(s)
print('fixture inserted')
