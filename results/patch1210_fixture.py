from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
fixture='''#1210 relative-clause subject inversion guard。`母が作ったパンを食べた`→canonical
# `作ったパンを母が食べた`(母が食べた=意味inversion)、`友達に借りた本を読んだ`→`友達に読んだ`
# inversion、`駅で買ったパン`→adjunct再帰属——explicit-subject reorderが連体節のが/に/でを
# main clauseと誤認するwrite-ack lying最悪class。が-segment内に過去verb+名詞+をの構造判別で
# honest-None化——main clause subject(`母がパンを食べた`)はsegment内過去verbなしで保護、
# 私/僕/俺は既存drop機構が正処理のためlookbehind除外。
import copy as _copy1210
game1210_saved_index = _copy1210.deepcopy(dict(srv.experience_index))
game1210_saved_knowledge = _copy1210.deepcopy(dict(srv.knowledge_index))
game1210_results = []
for game1210_w in (
    "昨日母が作ったパンを食べた",
    "昨日友達に借りた本を読んだ",
    "昨日自分で作ったパンを食べた",
    "昨日駅で買ったパンを食べた",
    "昨日私が作ったパンを食べた",
    "昨日母がパンを食べた",
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1210_w)
    game1210_results.append({k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")})
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1210_saved_index)
srv.knowledge_index.update(game1210_saved_knowledge)
game1210_ok = all((
    game1210_results[0] == {},
    game1210_results[1] == {},
    game1210_results[2] == {},
    game1210_results[3] == {},
    game1210_results[4] == {"作ったパン": ["昨日作ったパンを食べた"]},
    game1210_results[5] == {"パン": ["昨日パンを母が食べた"]},
))
print("game1210_relative_inversion_guard_ok:", game1210_ok)

'''
marker='#1209 duration+count double quantity guard。'
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
regmarker='    "game1209_duration_count_double_ok": game1209_ok,'
assert s.count(regmarker)==1
s=s.replace(regmarker,'    "game1210_relative_inversion_guard_ok": game1210_ok,\n'+regmarker,1)
p.write_text(s)
print('fixture1210 inserted')
