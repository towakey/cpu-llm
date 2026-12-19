from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
fixture='''#1204 count-度 fusion guard。`一度泳がなかった`のjunk key`一度泳`+`3度泳いだ`の
# nonsense object insertion`3度を泳いだ`——write-ack lying cluster。度はtemperature ambiguityで
# count counter未登録(回は対応済み)のためhonest-None化。negative intensifier拡張はpin設計
# (NEGATIVE_UNSUPPORTED_MODIFIER_RE negative scope哲学)に従いstripでなくreject——
# 初版strip実装はpin rationale矛盾でrevertした教訓。
import copy as _copy1204
game1204_saved_index = _copy1204.deepcopy(dict(srv.experience_index))
game1204_saved_knowledge = _copy1204.deepcopy(dict(srv.knowledge_index))
game1204_results = []
for game1204_w in (
    "昨日一度も泳がなかった",
    "昨日1度も泳がなかった",
    "昨日一度泳いだ",
    "昨日3度泳いだ",
    "昨日2度映画を見た",
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1204_w)
    game1204_results.append({k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")})
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1204_saved_index)
srv.knowledge_index.update(game1204_saved_knowledge)
game1204_ok = all((
    game1204_results[0] == {},
    game1204_results[1] == {},
    game1204_results[2] == {},
    game1204_results[3] == {},
    game1204_results[4] == {},
))
print("game1204_count_do_fusion_ok:", game1204_ok)

'''
marker='#1203 object-first topicalization guard。'
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
regmarker='    "game1203_object_first_topicalization_ok": game1203_ok,'
assert s.count(regmarker)==1
s=s.replace(regmarker,'    "game1204_count_do_fusion_ok": game1204_ok,\n'+regmarker,1)
p.write_text(s)
print('fixture1204 inserted')
