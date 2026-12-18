from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1170 multi-clause intransitive chain extraction+te-form steal guard。'''
new='''#1171 mid-chain movement destination extraction。`映画を見て計測館に行って本を読んだ`のdestination
# 無索引write-ack lying——movement_object early-returnが#1168抽出をbypass。映画/本/計測館/母は確立済み。
import copy as _copy1171
game1171_saved_index = _copy1171.deepcopy(dict(srv.experience_index))
game1171_saved_knowledge = _copy1171.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て計測館に行って本を読んだ")
game1171_a_dest = post("計測館の経験は？")
game1171_a_eiga = post("映画の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館に行って映画を見た")
game1171_b_dest = post("計測館の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母と計測館に行って映画を見た")
game1171_c_dest = post("計測館の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1171_saved_index)
srv.knowledge_index.update(game1171_saved_knowledge)
game1171_ok = all((
    game1171_a_dest == "昨日映画を見て計測館に行って本を読んだ。",
    game1171_a_eiga == "昨日映画を見て計測館に行って本を読んだ。",
    game1171_b_dest == "昨日計測館に行って映画を見た。",
    game1171_c_dest == "昨日母と計測館に行って映画を見た。",
))
print("game1171_midchain_movement_dest_ok:", game1171_ok)

#1170 multi-clause intransitive chain extraction+te-form steal guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1170_multi_clause_chain_ok": game1170_ok,'''
new3='''    "game1171_midchain_movement_dest_ok": game1171_ok,
    "game1170_multi_clause_chain_ok": game1170_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1171 inserted')
