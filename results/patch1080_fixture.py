from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1079 goal/source movement compound-index+まで fusion corruption修正。`計測館まで歩いた` は'''
assert s.count(marker)==1
block='''#1080 generalized movement destination compound-index。`子供を連れて計測館に行った`/`傘を持って
# 計測館に行った` はtransport object keyのみでdestinationから辿れずwrite-ack lying否定していた。
# surfaceは到着をassertするためtruthful key。recipient `母に送った` はtransfer verbなので衝突しない。
# 計測館/傘は確立済み、子供はcompanion lexicon既出。
import copy as _copy1080
game1080_saved_index = _copy1080.deepcopy(dict(srv.experience_index))
game1080_saved_knowledge = _copy1080.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1080_write = post("昨日子供を連れて計測館に行った")
game1080_transport = srv.experience_index.get("計測館") == ["昨日子供を連れて計測館に行った"] and "連れて計測館" not in srv.experience_index
game1080_dest_recall = post("計測館の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日傘を持って計測館に行った")
game1080_motte = srv.experience_index.get("計測館") == ["昨日傘を持って計測館に行った"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母にメールを送った")
game1080_recipient_nofalse = "母" not in srv.experience_index or srv.experience_index.get("母") == []
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館に行った")
game1080_plain = srv.experience_index.get("計測館") == ["昨日計測館に行った"] and len([k for k in srv.experience_index if not k.startswith("__")]) == 1
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1080_saved_index)
srv.knowledge_index.update(game1080_saved_knowledge)
game1080_ok = all((
    game1080_transport, game1080_motte, game1080_recipient_nofalse, game1080_plain,
    game1080_dest_recall == "昨日子供を連れて計測館に行った。",
    game1080_write == "はい。",
))
print("game1080_transport_destination_compound_index_ok:", game1080_ok)

'''
s=s.replace(marker,block+marker,1)
old='    "game1079_goal_source_compound_index_ok": game1079_ok,'
assert s.count(old)==1
s=s.replace(old,'    "game1080_transport_destination_compound_index_ok": game1080_ok,\n'+old,1)
p.write_text(s)
print('fixture1080 inserted')
