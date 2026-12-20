from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1086 chain第二clause adjunct-prefix strip。'''
new='''#1087 bare delete-shape routing修正。bare `最後のは嘘` がcorrection pipelineに入らずfact-write
# pathでgarbage fact `最後の=嘘` を保存し、撤回対象memoryは生存し続けるpre-existing lying-class
# corruptionだった(ackは返るのに削除されない)。is_correctionにdelete shape群を追加しcorruption
# pipelineへrouting、parse_event_correctionのnot-prefix branchでbare deleteを直接処理、さらに
# 解決不能時のfact-write fallthroughをis_fact_write gateで防止。映画/計測館/音楽/走り/母は確立済み。
import copy as _copy1087
game1087_saved_index = _copy1087.deepcopy(dict(srv.experience_index))
game1087_saved_knowledge = _copy1087.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母と映画を見た")
game1087_bare_uso = post("最後のは嘘")
game1087_deleted = not [k for k in srv.experience_index if not k.startswith("__")]
game1087_no_fact_pollution = "最後の" not in srv.knowledge_index
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館で走りながら音楽を聞いた")
post("最後のは嘘")
game1087_chain_delete = not [k for k in srv.experience_index if not k.startswith("__")]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("最後のは嘘")
game1087_empty_no_pollution = "最後の" not in srv.knowledge_index
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見た")
game1087_date_delete = post("昨日のは嘘")
game1087_date_deleted = not [k for k in srv.experience_index if not k.startswith("__")]
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1087_saved_index)
srv.knowledge_index.update(game1087_saved_knowledge)
game1087_ok = all((
    game1087_deleted, game1087_no_fact_pollution, game1087_chain_delete, game1087_empty_no_pollution, game1087_date_deleted,
    game1087_bare_uso == "はい。",
    game1087_date_delete == "はい。",
))
print("game1087_bare_delete_shape_routing_ok:", game1087_ok)

#1086 chain第二clause adjunct-prefix strip。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1086_chain_second_clause_adjunct_strip_ok": game1086_ok,'''
new3='''    "game1087_bare_delete_shape_routing_ok": game1087_ok,
    "game1086_chain_second_clause_adjunct_strip_ok": game1086_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1087 inserted')
