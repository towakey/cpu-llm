from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1169 verb-clause fact guard。'''
new='''#1170 multi-clause intransitive chain extraction+te-form steal guard。`泳いで走って寝た`の第一clause
# 無索引write-ack lyingと、`歩いて走って泳いだ`のintransitive garbage fact化を同時closure。
import copy as _copy1170
game1170_saved_index = _copy1170.deepcopy(dict(srv.experience_index))
game1170_saved_knowledge = _copy1170.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日泳いで走って寝た")
game1170_a_oyo = post("泳ぎの経験は？")
game1170_a_hashi = post("走りの経験は？")
game1170_a_ne = post("寝の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
game1170_b_resp = post("昨日歩いて走って泳いだ")
game1170_b_know = dict(srv.knowledge_index)
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日泳いで寝た")
game1170_c_oyo = post("泳ぎの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("猫ってかわいい")
game1170_d_know = dict(srv.knowledge_index)
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1170_saved_index)
srv.knowledge_index.update(game1170_saved_knowledge)
game1170_ok = all((
    game1170_a_oyo == "昨日泳いで走って寝た。",
    game1170_a_hashi == "昨日泳いで走って寝た。",
    game1170_a_ne == "昨日泳いで走って寝た。",
    game1170_b_know == {} and game1170_b_resp.startswith("すみません"),
    game1170_c_oyo == "昨日泳いで寝た。",
    game1170_d_know == {"猫": ["かわいい"]},
))
print("game1170_multi_clause_chain_ok:", game1170_ok)

#1169 verb-clause fact guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1169_verb_clause_fact_guard_ok": game1169_ok,'''
new3='''    "game1170_multi_clause_chain_ok": game1170_ok,
    "game1169_verb_clause_fact_guard_ok": game1169_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1170 inserted')
