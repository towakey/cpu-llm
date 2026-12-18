from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1119 zuni inverse recomposition。'''
new='''#1120 zuni object correction。`いや、雑誌を見ずに寝た`がzuni surfaceをmain-clause topicでparse
# するためrestatement扱い——negated-object memoryが生存し訂正が独立write化するcorrection-ack
# without effect。同zuni verb+同main tail+異objectは一意substitution——in-place rewrite、
# compound extraction reindexでkey交換は自動。exact zuni restatementも同armでnoop化。
# 映画/雑誌/寝は確立済み。
import copy as _copy1120
game1120_saved_index = _copy1120.deepcopy(dict(srv.experience_index))
game1120_saved_knowledge = _copy1120.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見ずに寝た")
game1120_corr = post("いや、雑誌を見ずに寝た")
game1120_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1120_surface = srv.experience_index.get("寝")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見ずに寝た")
game1120_restate = post("いや、映画を見ずに寝た")
game1120_restate_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1120_restate_len = len(srv.experience_index.get("寝", []))
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1120_saved_index)
srv.knowledge_index.update(game1120_saved_knowledge)
game1120_ok = all((
    game1120_corr == "はい。",
    game1120_keys == ["寝", "雑誌"],
    game1120_surface == ["昨日雑誌を見ずに寝た"],
    game1120_restate == "はい。",
    game1120_restate_keys == ["寝", "映画"],
    game1120_restate_len == 1,
))
print("game1120_zuni_object_correction_ok:", game1120_ok)

#1119 zuni inverse recomposition。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1119_zuni_inverse_recomposition_ok": game1119_ok,'''
new3='''    "game1120_zuni_object_correction_ok": game1120_ok,
    "game1119_zuni_inverse_recomposition_ok": game1119_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1120 inserted')
