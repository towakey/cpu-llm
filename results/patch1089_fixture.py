from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1088 chain plain query entailment。'''
new='''#1089 movement clause entailment。`計測館に行って映画を見た`のmemoryに`昨日計測館に行った？`が
# denialされるmovement frameのchain gapをobject frame(#1088)と同型のclause-substring照合で解消。
# roundtrip positive `行ってきました`のechoはtruthful(訪問は発生している)で意図的、negativeは
# polarity leniencyと同じくverbatim negative surfaceが見える。計測館/映画/測時台は確立済み。
import copy as _copy1089
game1089_saved_index = _copy1089.deepcopy(dict(srv.experience_index))
game1089_saved_knowledge = _copy1089.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館に行って映画を見た")
game1089_dest_query = post("昨日計測館に行った？")
game1089_date_mismatch = post("おととい計測館に行った？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館に行った")
game1089_control_exact = post("昨日計測館に行った？")
game1089_control_wrong_dest = post("昨日測時台に行った？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1089_saved_index)
srv.knowledge_index.update(game1089_saved_knowledge)
game1089_ok = all((
    game1089_dest_query == "昨日計測館に行って映画を見た。",
    game1089_control_exact == "昨日計測館に行った。",
    "まだ" in game1089_date_mismatch or "答えられません" in game1089_date_mismatch,
    "まだ" in game1089_control_wrong_dest or "覚えていません" in game1089_control_wrong_dest,
))
print("game1089_movement_clause_entailment_ok:", game1089_ok)

#1088 chain plain query entailment。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1088_chain_plain_query_entailment_ok": game1088_ok,'''
new3='''    "game1089_movement_clause_entailment_ok": game1089_ok,
    "game1088_chain_plain_query_entailment_ok": game1088_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1089 inserted')
