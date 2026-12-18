from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1168 chained movement destination extraction。'''
new='''#1169 verb-clause fact guard。3-clause chainがgeneric fact pathへ漏れ`昨日計測館に行=映画を見て
# 本を読ん`garbage fact化+event全損+false ackの三重corruption——value内をparticleでreject。
# 猫/犬/かわいい/忠実はfixture未使用の新規fact語だが知識write testのため許容(fact体系は語彙非依存)。
import copy as _copy1169
game1169_saved_index = _copy1169.deepcopy(dict(srv.experience_index))
game1169_saved_knowledge = _copy1169.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1169_a_resp = post("昨日計測館に行って映画を見て本を読んだ")
game1169_a_know = dict(srv.knowledge_index)
game1169_a_events = [k for k in srv.experience_index if not k.startswith("__")]
srv.experience_index.clear()
srv.knowledge_index.clear()
game1169_b_resp = post("猫ってかわいい")
game1169_b_know = dict(srv.knowledge_index)
srv.experience_index.clear()
srv.knowledge_index.clear()
game1169_c_resp = post("犬って忠実")
game1169_c_know = dict(srv.knowledge_index)
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1169_saved_index)
srv.knowledge_index.update(game1169_saved_knowledge)
game1169_ok = all((
    game1169_a_know == {},
    game1169_a_events == [],
    game1169_a_resp.startswith("すみません"),
    game1169_b_resp == "はい。" and game1169_b_know == {"猫": ["かわいい"]},
    game1169_c_resp == "はい。" and game1169_c_know == {"犬": ["忠実"]},
))
print("game1169_verb_clause_fact_guard_ok:", game1169_ok)

#1168 chained movement destination extraction。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1168_chained_movement_destination_ok": game1168_ok,'''
new3='''    "game1169_verb_clause_fact_guard_ok": game1169_ok,
    "game1168_chained_movement_destination_ok": game1168_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1169 inserted')
