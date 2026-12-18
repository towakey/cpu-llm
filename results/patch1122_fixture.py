from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1121 ないで zuni variant。'''
new='''#1122 zuni adjunct correction。`いや、母と映画を見ずに寝た`がcompanion前置のままcanonical化
# されるため#1120のobject-anchored regexが落空し独立write化——correction-ack without effect。
# zuni frame直接fullmatchで両surfaceをparseしnegobj/stem/action一致+adjunct差異でsubstitution、
# input canonical surface自体がtruthful再構成。映画/寝/母/父/雑誌は確立済み。
import copy as _copy1122
game1122_saved_index = _copy1122.deepcopy(dict(srv.experience_index))
game1122_saved_knowledge = _copy1122.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見ずに寝た")
game1122_corr = post("いや、母と映画を見ずに寝た")
game1122_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1122_surface = list(srv.experience_index.get("寝", []))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見ずに母と寝た")
game1122_zm = post("いや、父と映画を見ずに寝た")
game1122_zm_surface = list(srv.experience_index.get("寝", []))
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1122_saved_index)
srv.knowledge_index.update(game1122_saved_knowledge)
game1122_ok = all((
    game1122_corr == "はい。",
    game1122_keys == ["寝", "母", "映画"],
    game1122_surface == ["昨日母と映画を見ずに寝た"],
    game1122_zm == "はい。",
    game1122_zm_surface == ["昨日父と映画を見ずに寝た"],
))
print("game1122_zuni_adjunct_correction_ok:", game1122_ok)

#1121 ないで zuni variant。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1121_naide_zuni_variant_ok": game1121_ok,'''
new3='''    "game1122_zuni_adjunct_correction_ok": game1122_ok,
    "game1121_naide_zuni_variant_ok": game1121_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1122 inserted')
