from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1075 purpose-form movement destination compound-index。`映画を見に計測館に行った` はobject key'''
assert s.count(marker)==1
block='''#1076 location adjunct compound-index+ため-purpose destination。`計測館で映画を見た`/`計測館で泳いだ` は
# 場所がsurfaceにassertされるのに場所keyから辿れずwrite-ack lying否定していた。`見るため` variantは
# #1075と同根。計測館/映画は確立済みfixture noun、泳ぎも確立済み。te-form `泳いで` の false positiveは
# 末尾い/ん exclusionで除外。
import copy as _copy1076
game1076_saved_index = _copy1076.deepcopy(dict(srv.experience_index))
game1076_saved_knowledge = _copy1076.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1076_write = post("昨日計測館で映画を見た")
game1076_obj_keys = "計測館" in srv.experience_index and srv.experience_index.get("映画") == ["昨日映画を計測館で見た"]
game1076_obj_recall = post("計測館の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館で泳いだ")
game1076_intrans_keys = "計測館" in srv.experience_index and srv.experience_index.get("泳ぎ") == ["昨日計測館で泳いだ"]
game1076_intrans_recall = post("計測館の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見るため計測館に行った")
game1076_tame_keys = "計測館" in srv.experience_index
game1076_tame_recall = post("計測館の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母と計測館で映画を見た")
game1076_companion_key = srv.experience_index.get("計測館") == ["昨日映画を母と計測館で見た"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て泳いだ")
game1076_te_chain = "計測館" not in srv.experience_index and "泳い" not in srv.experience_index and srv.experience_index.get("泳ぎ") is not None
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館で3回映画を見た")
game1076_count_key = "計測館" in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見に計測館に行った")
game1076_ni_regression = srv.experience_index.get("計測館") == ["昨日映画を見に計測館に行った"]
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1076_saved_index)
srv.knowledge_index.update(game1076_saved_knowledge)
game1076_ok = all((
    game1076_obj_keys, game1076_intrans_keys, game1076_tame_keys, game1076_companion_key,
    game1076_te_chain, game1076_count_key, game1076_ni_regression,
    game1076_obj_recall == "昨日映画を計測館で見た。",
    game1076_intrans_recall == "昨日計測館で泳いだ。",
    game1076_tame_recall == "昨日映画を見るため計測館に行った。",
    game1076_write == "はい。",
))
print("game1076_location_compound_index_ok:", game1076_ok)

'''
s=s.replace(marker,block+marker,1)
old='    "game1075_purpose_destination_compound_index_ok": game1075_ok,'
assert s.count(old)==1
s=s.replace(old,'    "game1076_location_compound_index_ok": game1076_ok,\n'+old,1)
p.write_text(s)
print('fixture1076 inserted')
