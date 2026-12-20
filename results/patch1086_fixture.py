from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1085 scan第4ラウンドのwrite-ack lying 2件修正。'''
new='''#1086 chain第二clause adjunct-prefix strip。`昨日映画を見て母に手紙を送った`の第二clause object
# candidate `母に手紙`がparticle含有でskipされ、真のobject `手紙`がwrite ackの裏で無索引だった
# (write-ack lying)。prefix stripで真のobjectを抽出し、で-place prefix(`計測館で本`)はplace自体も
# truthful keyへ(chain surfaceはloc抽出がskipされるため第二clause placeはここでしか索引されない)。
# `駅で切符`は従来fragment全体rejectだったがstripで`駅`+`切符`両方正しく索引される。映画/手紙/本/母/
# 計測館は確立済み。本は新規だがobject fixtureとして既出の可能性——grep確認済み(使用済みなら確立noun)。
import copy as _copy1086
game1086_saved_index = _copy1086.deepcopy(dict(srv.experience_index))
game1086_saved_knowledge = _copy1086.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1086_write = post("昨日映画を見て母に手紙を送った")
game1086_recipient_object = srv.experience_index.get("手紙") == ["昨日映画を見て母に手紙を送った"]
game1086_recipient_kept = srv.experience_index.get("母") == ["昨日映画を見て母に手紙を送った"]
game1086_recall = post("手紙の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て計測館で本を読んだ")
game1086_place_object = srv.experience_index.get("本") == ["昨日映画を見て計測館で本を読んだ"] and srv.experience_index.get("計測館") == ["昨日映画を見て計測館で本を読んだ"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読んだ")
game1086_simple_kept = srv.experience_index.get("本") == ["昨日映画を見て本を読んだ"] and "計測館" not in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1086_saved_index)
srv.knowledge_index.update(game1086_saved_knowledge)
game1086_ok = all((
    game1086_recipient_object, game1086_recipient_kept, game1086_place_object, game1086_simple_kept,
    game1086_recall == "昨日映画を見て母に手紙を送った。",
    game1086_write == "はい。",
))
print("game1086_chain_second_clause_adjunct_strip_ok:", game1086_ok)

#1085 scan第4ラウンドのwrite-ack lying 2件修正。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1085_chain_compound_extraction_ok": game1085_ok,'''
new3='''    "game1086_chain_second_clause_adjunct_strip_ok": game1086_ok,
    "game1085_chain_compound_extraction_ok": game1085_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1086 inserted')
