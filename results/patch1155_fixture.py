from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1154 concessive connector split。'''
new='''#1155 past-sequential たら split。`映画を見たら寝た`はpast-sequentialで両句true——
# remainder past-tense限定でhypothetical conditional(`見たら連絡する`)を構造除外。映画/寝は確立済み。
import copy as _copy1155
game1155_saved_index = _copy1155.deepcopy(dict(srv.experience_index))
game1155_saved_knowledge = _copy1155.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見たら寝た")
game1155_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1155_saved_index)
srv.knowledge_index.update(game1155_saved_knowledge)
game1155_ok = all((
    game1155_keys == {"映画": ["昨日映画を見た"], "寝": ["寝た"]},
))
print("game1155_tara_sequential_split_ok:", game1155_ok)

#1154 concessive connector split。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1154_concessive_listing_split_ok": game1154_ok,'''
new3='''    "game1155_tara_sequential_split_ok": game1155_ok,
    "game1154_concessive_listing_split_ok": game1154_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1155 inserted')
