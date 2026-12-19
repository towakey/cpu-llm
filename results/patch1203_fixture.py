from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
fixture='''#1203 object-first topicalization guard。`映画昨日見た`のfusion corruption——
# topic`映画昨日`+nonsense surface`映画昨日を見た`のwrite-ack lying。date word含有topicは
# 日本語名詞として存在しないためhonest-None化。
import copy as _copy1203
game1203_saved_index = _copy1203.deepcopy(dict(srv.experience_index))
game1203_saved_knowledge = _copy1203.deepcopy(dict(srv.knowledge_index))
game1203_results = []
for game1203_w in (
    "映画昨日見た",
    "パン昨日食べた",
):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    post(game1203_w)
    game1203_results.append({k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")})
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1203_saved_index)
srv.knowledge_index.update(game1203_saved_knowledge)
game1203_ok = all((
    game1203_results[0] == {},
    game1203_results[1] == {},
))
print("game1203_object_first_topicalization_ok:", game1203_ok)

'''
marker='#1202 frequency adverb steal。'
assert s.count(marker)==1
s=s.replace(marker,fixture+marker,1)
regmarker='    "game1202_frequency_adverb_ok": game1202_ok,'
assert s.count(regmarker)==1
s=s.replace(regmarker,'    "game1203_object_first_topicalization_ok": game1203_ok,\n'+regmarker,1)
p.write_text(s)
print('fixture1203 inserted')
