from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1120 zuni object correction。'''
new='''#1121 ないで zuni variant。`映画を見ないで寝た`はずにと同じnegated non-action connectiveで
# stem形状も同一(見+ないで/見+ずに)だがwrite honest-Noneだったcoverage gap。polite normalization
# precedent(`見ました`→`見た`)でcanonical`ずに`へ再構成——indexing/inverse/object correctionは
# 全て無償compose。routingはchain形状regex(`を+stem+ないで`)でgateし非chain`ないで`の既存routing
# を保全。映画/寝は確立済み。
import copy as _copy1121
game1121_saved_index = _copy1121.deepcopy(dict(srv.experience_index))
game1121_saved_knowledge = _copy1121.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1121_write = post("昨日映画を見ないで寝た")
game1121_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1121_surface = srv.experience_index.get("寝")
game1121_inverse = post("いや、映画を見た")
game1121_inv_surface = srv.experience_index.get("寝")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1121_saved_index)
srv.knowledge_index.update(game1121_saved_knowledge)
game1121_ok = all((
    game1121_write == "はい。",
    game1121_keys == ["寝", "映画"],
    game1121_surface == ["昨日映画を見ずに寝た"],
    game1121_inverse == "はい。",
    game1121_inv_surface == ["昨日映画を見て寝た"],
))
print("game1121_naide_zuni_variant_ok:", game1121_ok)

#1120 zuni object correction。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1120_zuni_object_correction_ok": game1120_ok,'''
new3='''    "game1121_naide_zuni_variant_ok": game1121_ok,
    "game1120_zuni_object_correction_ok": game1120_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1121 inserted')
