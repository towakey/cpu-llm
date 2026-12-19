from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
fixture='''#1209 duration+count double quantity guard。`2時間3回泳いだ`→fake count key`3回`+
# nonsense insertion`3回を2時間泳いだ`、`2時間3回確認した`→junk key`3回確認`のwrite-ack
# lying corruption——両量詞を保持するframe不在のためuniform honest-None化(count-first orderは
# 元来honest-None)。object surface reorder`3回2時間見た`もcount correction機構不整合のため拒否。
import copy as _copy1209
game1209_saved_index = _copy1209.deepcopy(dict(srv.experience_index))
game1209_saved_knowledge = _copy1209.deepcopy(dict(srv.knowledge_index))
game1209_results = []
for game1209_w in (
    "昨日2時間3回泳いだ",
    "昨日1時間2回走った",
    "昨日2時間3回確認した",
    "昨日2時間3回映画を見た",
    "昨日2時間泳いだ",
    "昨日3回泳いだ",
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1209_w)
    game1209_results.append({k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")})
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1209_saved_index)
srv.knowledge_index.update(game1209_saved_knowledge)
game1209_ok = all((
    game1209_results[0] == {},
    game1209_results[1] == {},
    game1209_results[2] == {},
    game1209_results[3] == {},
    game1209_results[4] == {"泳ぎ": ["昨日2時間泳いだ"]},
    game1209_results[5] == {"泳ぎ": ["昨日3回泳いだ"]},
))
print("game1209_duration_count_double_ok:", game1209_ok)

'''
marker='#1208 list-etc/until-clause/tsutsu fusion guard'
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
regmarker='    "game1208_listetc_until_tsutsu_ok": game1208_ok,'
assert s.count(regmarker)==1
s=s.replace(regmarker,'    "game1209_duration_count_double_ok": game1209_ok,\n'+regmarker,1)
p.write_text(s)
print('fixture1209 inserted')
