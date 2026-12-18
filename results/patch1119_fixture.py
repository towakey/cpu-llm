from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1118 chain inverse recomposition。'''
new='''#1119 zuni inverse recomposition。`映画を見ずに寝た`+`いや、映画を見た`が3段階で不通——
# (1)zuni surfaceはparseで`見ずに`adjunct化しfallback未到达、(2)positive endingのためcandidate
# enumerationがskip、(3)`ずに`はnegative endingでなくmatcher不通。positive inverseは否定された
# non-actionのassert——te/past stem共有で`見た`→`見て` mechanical conversionし`映画を見て寝た`へ
# in-place再構成。映画/寝/本は確立済み。
import copy as _copy1119
game1119_saved_index = _copy1119.deepcopy(dict(srv.experience_index))
game1119_saved_knowledge = _copy1119.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見ずに寝た")
game1119_corr = post("いや、映画を見た")
game1119_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1119_surface = srv.experience_index.get("寝")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日本を読まずに寝た")
game1119_godan = post("いや、本を読んだ")
game1119_godan_surface = srv.experience_index.get("寝")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1119_saved_index)
srv.knowledge_index.update(game1119_saved_knowledge)
game1119_ok = all((
    game1119_corr == "はい。",
    game1119_keys == ["寝", "映画"],
    game1119_surface == ["昨日映画を見て寝た"],
    game1119_godan == "はい。",
    game1119_godan_surface == ["昨日本を読んで寝た"],
))
print("game1119_zuni_inverse_recomposition_ok:", game1119_ok)

#1118 chain inverse recomposition。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1118_chain_inverse_recomposition_ok": game1118_ok,'''
new3='''    "game1119_zuni_inverse_recomposition_ok": game1119_ok,
    "game1118_chain_inverse_recomposition_ok": game1118_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1119 inserted')
