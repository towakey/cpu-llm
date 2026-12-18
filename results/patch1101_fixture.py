from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1100 intransitive te-form coverage拡張。'''
new='''#1101 chain second-clause companion indexing。`昨日映画を見て母と本を読んだ`の第二clause companion`母`は
# companion stripがindexせずdropしていたため`母の経験は？`denialのwrite-ack lying(scan 13)。
# recipient/place headと同様にcompanion headもtopicsに追加。第一clause companion(`母と映画を見て…`)は
# companion extractionのchain-skipと同根で別件backlog。映画/母/本は確立済み。
import copy as _copy1101
game1101_saved_index = _copy1101.deepcopy(dict(srv.experience_index))
game1101_saved_knowledge = _copy1101.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1101_write = post("昨日映画を見て母と本を読んだ")
game1101_keys = srv.experience_index.get("母") == ["昨日映画を見て母と本を読んだ"] and srv.experience_index.get("本") == ["昨日映画を見て母と本を読んだ"]
game1101_recall = post("母の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1101_saved_index)
srv.knowledge_index.update(game1101_saved_knowledge)
game1101_ok = all((
    game1101_keys,
    game1101_recall == "昨日映画を見て母と本を読んだ。",
    game1101_write == "はい。",
))
print("game1101_chain_companion_indexing_ok:", game1101_ok)

#1100 intransitive te-form coverage拡張。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1100_intransitive_teform_coverage_ok": game1100_ok,'''
new3='''    "game1101_chain_companion_indexing_ok": game1101_ok,
    "game1100_intransitive_teform_coverage_ok": game1100_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1101 inserted')
