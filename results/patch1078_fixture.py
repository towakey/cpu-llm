from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
marker='''#1077 movement-first object chain。`計測館に行って映画を見た` は multi-event parse未対応で'''
assert s.count(marker)==1
block='''#1078 companion compound-index+single-と list split。`母と映画を見た`/`母と計測館に行った` は
# companionがsurfaceにassertされるのに`母の経験は？`が否定するwrite-ack lying(person keyは
# `母が来た`で既存design)。`卵と牛乳を買った`は2-element listが`卵と牛乳`にfuseし卵/牛乳から
# 辿れなかった——companion-first guardが既にdisambiguationを担うため>=2 gateは不要だった。
# 映画/計測館/母/友達は確立済み、卵/牛乳/パンはlist fixtureで既出。
import copy as _copy1078
game1078_saved_index = _copy1078.deepcopy(dict(srv.experience_index))
game1078_saved_knowledge = _copy1078.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1078_write = post("昨日母と映画を見た")
game1078_companion = srv.experience_index.get("母") == ["昨日映画を母と見た"]
game1078_mother_recall = post("母の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館に母と行った")
game1078_movement_companion = srv.experience_index.get("母") == ["昨日母と計測館に行った"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日卵と牛乳を買った")
game1078_list2 = srv.experience_index.get("卵") == ["昨日卵と牛乳を買った"] and srv.experience_index.get("牛乳") == ["昨日卵と牛乳を買った"]
game1078_egg_recall = post("卵の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日友達と映画を見た")
game1078_nosplit = srv.experience_index.get("映画") == ["昨日映画を友達と見た"] and "友達" in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日卵と牛乳とパンを買った")
game1078_list3 = all(srv.experience_index.get(k) == ["昨日卵と牛乳とパンを買った"] for k in ("卵", "牛乳", "パン"))
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1078_saved_index)
srv.knowledge_index.update(game1078_saved_knowledge)
game1078_ok = all((
    game1078_companion, game1078_movement_companion, game1078_list2, game1078_nosplit, game1078_list3,
    game1078_mother_recall == "昨日映画を母と見た。",
    game1078_egg_recall == "昨日卵と牛乳を買った。",
    game1078_write == "はい。",
))
print("game1078_companion_compound_index_ok:", game1078_ok)

'''
s=s.replace(marker,block+marker,1)
old='    "game1077_movement_object_chain_ok": game1077_ok,'
assert s.count(old)==1
s=s.replace(old,'    "game1078_companion_compound_index_ok": game1078_ok,\n'+old,1)
p.write_text(s)
print('fixture1078 inserted')
