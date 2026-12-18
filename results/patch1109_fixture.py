from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1108 quantity-led chained object strip。'''
new='''#1109 movement-object chain pre-movement adjunct indexing。compound extractionのmovement_object
# branchはearly returnで全抽出をbypass——`母と計測館に行って映画を見た`の母が無索引のwrite-ack lying。
# pre-movement segmentのcompanion/place head抽出を追加。母/計測館/映画/家は確立済み。
import copy as _copy1109
game1109_saved_index = _copy1109.deepcopy(dict(srv.experience_index))
game1109_saved_knowledge = _copy1109.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母と計測館に行って映画を見た")
game1109_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1109_mother = post("母の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館に行って映画を見た")
game1109_control_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1109_saved_index)
srv.knowledge_index.update(game1109_saved_knowledge)
game1109_ok = all((
    game1109_keys == ["映画", "母", "計測館"],
    game1109_mother == "昨日母と計測館に行って映画を見た。",
    game1109_control_keys == ["映画", "計測館"],
))
print("game1109_movement_chain_adjunct_ok:", game1109_ok)

#1108 quantity-led chained object strip。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1108_quantity_chained_object_ok": game1108_ok,'''
new3='''    "game1109_movement_chain_adjunct_ok": game1109_ok,
    "game1108_quantity_chained_object_ok": game1108_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1109 inserted')
