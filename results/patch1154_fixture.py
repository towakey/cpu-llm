from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1153 temporal-subordinate clause split。'''
new='''#1154 concessive/listing connector split。`疲れたのに/が/し`——concession/listingはdiscourse構造で
# 両句true——past-tense anchoringでsubject が/句末し非衝突。疲れ/泳ぎ/寝/映画/母は確立済み。
import copy as _copy1154
game1154_saved_index = _copy1154.deepcopy(dict(srv.experience_index))
game1154_saved_knowledge = _copy1154.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日疲れたのに泳いだ")
game1154_noni_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日疲れたが泳いだ")
game1154_ga_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日疲れたし寝た")
game1154_shi_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母が映画を見た")
game1154_r_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1154_saved_index)
srv.knowledge_index.update(game1154_saved_knowledge)
game1154_ok = all((
    game1154_noni_keys == {"疲れ": ["昨日疲れた"], "泳ぎ": ["泳いだ"]},
    game1154_ga_keys == {"疲れ": ["昨日疲れた"], "泳ぎ": ["泳いだ"]},
    game1154_shi_keys == {"疲れ": ["昨日疲れた"], "寝": ["寝た"]},
    game1154_r_keys == {"映画": ["昨日映画を母が見た"]},
))
print("game1154_concessive_listing_split_ok:", game1154_ok)

#1153 temporal-subordinate clause split。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1153_temporal_subordinate_split_ok": game1153_ok,'''
new3='''    "game1154_concessive_listing_split_ok": game1154_ok,
    "game1153_temporal_subordinate_split_ok": game1153_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1154 inserted')
