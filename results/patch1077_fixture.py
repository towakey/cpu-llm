from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1076 location adjunct compound-index+ため-purpose destination。`計測館で映画を見た`/`計測館で泳いだ` は'''
assert s.count(marker)==1
block='''#1077 movement-first object chain。`計測館に行って映画を見た` は multi-event parse未対応で
# explicit reject guardがありhonest-Noneだった。訪問とobject行為の両方がassertされるため
# destination primary+object compound-indexはtruthful。計測館/映画は確立済みfixture noun。
import copy as _copy1077
game1077_saved_index = _copy1077.deepcopy(dict(srv.experience_index))
game1077_saved_knowledge = _copy1077.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1077_write = post("昨日計測館に行って映画を見た")
game1077_keys = srv.experience_index.get("計測館") == ["昨日計測館に行って映画を見た"] and "映画" in srv.experience_index
game1077_dest_recall = post("計測館の経験は？")
game1077_obj_recall = post("映画の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て計測館に行った")
game1077_reverse = srv.experience_index.get("映画") == ["昨日映画を見て計測館に行った"] and len([k for k in srv.experience_index if not k.startswith("__")]) == 1
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館に行って泳いだ")
game1077_intrans = "計測館" in srv.experience_index and "泳ぎ" in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日コーヒーを飲んで映画を見た")
game1077_objchain = "計測館" not in srv.experience_index and "映画" in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1077_saved_index)
srv.knowledge_index.update(game1077_saved_knowledge)
game1077_ok = all((
    game1077_keys, game1077_reverse, game1077_intrans, game1077_objchain,
    game1077_dest_recall == "昨日計測館に行って映画を見た。",
    game1077_obj_recall == "昨日計測館に行って映画を見た。",
    game1077_write == "はい。",
))
print("game1077_movement_object_chain_ok:", game1077_ok)

'''
s=s.replace(marker,block+marker,1)
old='    "game1076_location_compound_index_ok": game1076_ok,'
assert s.count(old)==1
s=s.replace(old,'    "game1077_movement_object_chain_ok": game1077_ok,\n'+old,1)
p.write_text(s)
print('fixture1077 inserted')
