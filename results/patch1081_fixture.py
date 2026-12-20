from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''game1080_recipient_nofalse = "母" not in srv.experience_index or srv.experience_index.get("母") == []'''
new='''game1080_recipient_nofalse = srv.experience_index.get("母") == ["昨日メールを母に送った"]  # flip in #1081: recipient compound-index now keys 母 truthfully'''
assert s.count(old)==1
s=s.replace(old,new,1)
# insert game1081 fixture before game1080 block comment
old2='''#1080 generalized movement destination compound-index。'''
new2='''#1081 transfer recipient compound-index。`昨日母に手紙を送った` はcanonical `手紙を母に送った` で
# object keyのみ、recipient `母` から辿れずwrite-ack lying否定していた。surfaceはrecipientの関与を
# assertするためtruthful key。`母からもらった` は#1079のから抽出で既に開通済み。lookaheadを
# transfer verb stemに限定し、movement destination `計測館に行った` やmeeting `母に会った` は発火しない。
# 手紙は新規fixture noun(grep count 0確認済み)、母/計測館は確立済み。
import copy as _copy1081
game1081_saved_index = _copy1081.deepcopy(dict(srv.experience_index))
game1081_saved_knowledge = _copy1081.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1081_write = post("昨日母に手紙を送った")
game1081_recipient = srv.experience_index.get("母") == ["昨日手紙を母に送った"]
game1081_object_kept = srv.experience_index.get("手紙") == ["昨日手紙を母に送った"]
game1081_recall = post("母の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母に手紙を送らなかった")
game1081_negative = srv.experience_index.get("母") == ["昨日手紙を母に送らなかった"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館に行った")
game1081_movement_unaffected = len([k for k in srv.experience_index if not k.startswith("__")]) == 1
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1081_saved_index)
srv.knowledge_index.update(game1081_saved_knowledge)
game1081_ok = all((
    game1081_recipient, game1081_object_kept, game1081_negative, game1081_movement_unaffected,
    game1081_recall == "昨日手紙を母に送った。",
    game1081_write == "はい。",
))
print("game1081_transfer_recipient_compound_index_ok:", game1081_ok)

#1080 generalized movement destination compound-index。'''
assert s.count(old2)==1
s=s.replace(old2,new2,1)
old3='''    "game1080_transport_destination_compound_index_ok": game1080_ok,'''
new3='''    "game1081_transfer_recipient_compound_index_ok": game1081_ok,
    "game1080_transport_destination_compound_index_ok": game1080_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1081 inserted')
