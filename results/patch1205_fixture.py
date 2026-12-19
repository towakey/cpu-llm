from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
fixture='''#1205 mimetic adverb steal batch。`ふらふらを泳いだ`/`うろうろを泳いだ`/`そのそを泳いだ`の
# nonsense surface cluster——っXり構造guard(line 6223)がreduplication classを覆わず。
# manner drop哲学(#1199)でlead strip化、coverage化も兼ねる。
import copy as _copy1205
game1205_saved_index = _copy1205.deepcopy(dict(srv.experience_index))
game1205_saved_knowledge = _copy1205.deepcopy(dict(srv.knowledge_index))
game1205_results = []
for game1205_w in (
    "昨日ふらふら泳いだ",
    "昨日うろうろ泳いだ",
    "昨日のそのそ泳いだ",
    "昨日まったり泳いだ",
    "昨日てくてく歩いた",
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1205_w)
    game1205_results.append({k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")})
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1205_saved_index)
srv.knowledge_index.update(game1205_saved_knowledge)
game1205_ok = all((
    game1205_results[0] == {"泳ぎ": ["昨日泳いだ"]},
    game1205_results[1] == {"泳ぎ": ["昨日泳いだ"]},
    game1205_results[2] == {"泳ぎ": ["昨日泳いだ"]},
    game1205_results[3] == {"泳ぎ": ["昨日泳いだ"]},
    game1205_results[4] == {"歩き": ["昨日歩いた"]},
))
print("game1205_mimetic_adverb_ok:", game1205_ok)

'''
marker='#1204 count-度 fusion guard。'
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
regmarker='    "game1204_count_do_fusion_ok": game1204_ok,'
assert s.count(regmarker)==1
s=s.replace(regmarker,'    "game1205_mimetic_adverb_ok": game1205_ok,\n'+regmarker,1)
p.write_text(s)
print('fixture1205 inserted')
