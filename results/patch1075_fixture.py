from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1074 intransitive/suru たり-listing write。`泳いだりした`/`確認したりした` が fake topic'''
assert s.count(marker)==1
block='''#1075 purpose-form movement destination compound-index。`映画を見に計測館に行った` はobject key
# `映画` のみで destination `計測館` からは辿れず `計測館の経験は？` が write-ack lying否定していた。
# purposeは不確かだがgoing自体はassertされるためdestination keyへのcompound-indexはtruthful。
# 映画/計測館は確立済みfixture/lexicon noun。
import copy as _copy1075
game1075_saved_index = _copy1075.deepcopy(dict(srv.experience_index))
game1075_saved_knowledge = _copy1075.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1075_write = post("昨日映画を見に計測館に行った")
game1075_keys = "計測館" in srv.experience_index and srv.experience_index.get("映画") == ["昨日映画を見に計測館に行った"]
game1075_dest_recall = post("計測館の経験は？")
game1075_dest_query = post("昨日計測館に行った？")
game1075_object_recall = post("映画の経験は？")
game1075_exact = post("昨日映画を見に計測館に行った？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見に計測館に行かなかった")
game1075_neg_keys = "計測館" in srv.experience_index
game1075_neg_exact = post("昨日計測館に行かなかった？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("明日映画を見に計測館に行く")
game1075_future_keys = "計測館" in srv.experience_index
game1075_future_query = post("明日計測館に行く？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見に計測館に行ってきた")
game1075_roundtrip_keys = "計測館" in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館に行った")
game1075_plain_keys = srv.experience_index.get("計測館") == ["昨日計測館に行った"] and len([k for k in srv.experience_index if not k.startswith("__")]) == 1
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1075_saved_index)
srv.knowledge_index.update(game1075_saved_knowledge)
game1075_ok = all((
    game1075_keys, game1075_neg_keys, game1075_future_keys, game1075_roundtrip_keys, game1075_plain_keys,
    game1075_dest_recall == "昨日映画を見に計測館に行った。",
    game1075_dest_query == "昨日映画を見に計測館に行った。",
    game1075_object_recall == "昨日映画を見に計測館に行った。",
    game1075_exact == "昨日映画を見に計測館に行った。",
    game1075_neg_exact == "昨日映画を見に計測館に行かなかった。",
    game1075_future_query == "はい。明日映画を見に計測館に行く予定。",
    game1075_write == "はい。",
))
print("game1075_purpose_destination_compound_index_ok:", game1075_ok)

'''
s=s.replace(marker,block+marker,1)
old='    "game1074_intransitive_tari_write_ok": game1074_ok,'
assert s.count(old)==1
s=s.replace(old,'    "game1075_purpose_destination_compound_index_ok": game1075_ok,\n'+old,1)
p.write_text(s)
print('fixture1075 inserted')
