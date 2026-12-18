from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1098 subordinate-marker chain correction guard。'''
new='''#1099 intransitive te-chain first-clause indexing。`昨日泳いで寝た`は第一clause activity`泳いで`が
# ACTIVITY_TE_ACTIONSになくchain regex不通で、primary`寝`のみの索引——`泳ぎの経験は？`がdenialになる
# write-ack lyingだった(scan/probeで発見)。te-form/pastはstem+euphonic prefixを共有しlexicon逆引きは
# 閉世界deterministic——泳いで/走って/歩いての3 entryをACTIVITY_TE_ACTIONSに追加し既存chain
# architectureに乗せる。compound extractorがfinal action topic(寝/帰り)を無償索引。
# 泳ぎ/走り/歩き/寝/帰りは確立済み。
import copy as _copy1099
game1099_saved_index = _copy1099.deepcopy(dict(srv.experience_index))
game1099_saved_knowledge = _copy1099.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1099_write = post("昨日泳いで寝た")
game1099_keys = srv.experience_index.get("泳ぎ") == ["昨日泳いで寝た"] and srv.experience_index.get("寝") == ["昨日泳いで寝た"]
game1099_recall_swim = post("泳ぎの経験は？")
game1099_recall_sleep = post("寝の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日走って帰った")
game1099_run = srv.experience_index.get("走り") == ["昨日走って帰った"] and srv.experience_index.get("帰り") == ["昨日走って帰った"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日泳いだ")
game1099_plain = srv.experience_index.get("泳ぎ") == ["昨日泳いだ"]
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1099_saved_index)
srv.knowledge_index.update(game1099_saved_knowledge)
game1099_ok = all((
    game1099_keys, game1099_run, game1099_plain,
    game1099_recall_swim == "昨日泳いで寝た。",
    game1099_recall_sleep == "昨日泳いで寝た。",
    game1099_write == "はい。",
))
print("game1099_intransitive_techain_indexing_ok:", game1099_ok)

#1098 subordinate-marker chain correction guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1098_subordinate_chain_guard_ok": game1098_ok,'''
new3='''    "game1099_intransitive_techain_indexing_ok": game1099_ok,
    "game1098_subordinate_chain_guard_ok": game1098_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1099 inserted')
