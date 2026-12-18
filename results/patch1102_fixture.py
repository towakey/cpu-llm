from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1101 chain second-clause companion indexing。'''
new='''#1102 chain first-clause adjunct extraction+place-で fusion修正。`昨日母と映画を見て本を読んだ`の第一clause
# companion/`昨日計測館で映画を見て本を読んだ`のplaceはcompanion/place extractionのchain-skipで無索引
# (write-ack lying)。canonical surfaceはadjunctを第一を後に移すため、第二を前のsegmentが正確に第一clause
# adjunctを持つ。副次発見: place-でがraw_topics regexのconnective誤matchとなりcandidate`見て本` fusionで
# object`本`自体が無索引だったpre-existing corruption——objectsは`て`を含まないためte-form fragment stripで
# object回収。母/計測館/映画/本は確立済み。
import copy as _copy1102
game1102_saved_index = _copy1102.deepcopy(dict(srv.experience_index))
game1102_saved_knowledge = _copy1102.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1102_write = post("昨日母と映画を見て本を読んだ")
game1102_comp = srv.experience_index.get("母") == ["昨日映画を母と見て本を読んだ"]
game1102_recall = post("母の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館で映画を見て本を読んだ")
game1102_place = srv.experience_index.get("計測館") == ["昨日映画を計測館で見て本を読んだ"] and srv.experience_index.get("本") == ["昨日映画を計測館で見て本を読んだ"] and "見て本" not in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1102_saved_index)
srv.knowledge_index.update(game1102_saved_knowledge)
game1102_ok = all((
    game1102_comp, game1102_place,
    game1102_recall == "昨日映画を母と見て本を読んだ。",
    game1102_write == "はい。",
))
print("game1102_chain_firstclause_adjunct_ok:", game1102_ok)

#1101 chain second-clause companion indexing。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1101_chain_companion_indexing_ok": game1101_ok,'''
new3='''    "game1102_chain_firstclause_adjunct_ok": game1102_ok,
    "game1101_chain_companion_indexing_ok": game1101_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1102 inserted')
