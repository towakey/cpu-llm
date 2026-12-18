from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1097 chain object correction。'''
new='''#1098 subordinate-marker chain correction guard。#1097のclause substitutionは`ながら`/`ずに`を含む
# surfaceでmarker内の助詞がcharset境界になりobject matchがmarker内開始でcorruption化していた
# (`走りながら音楽を`→object`ら音楽`→`ながラジオを`)。subordinate-marker surfaceはte-chainでなく
# design scope外——guardでskipしindependent-write fallthrough(従来挙動)に戻す。te-chainは無傷。
# 走り/音楽/映画/本/雑誌は確立済み。
import copy as _copy1098
game1098_saved_index = _copy1098.deepcopy(dict(srv.experience_index))
game1098_saved_knowledge = _copy1098.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日走りながら音楽を聞いた")
post("いや、ラジオを聞いた")
game1098_nagara_safe = srv.experience_index.get("音楽") == ["昨日走りながら音楽を聞いた"] and all("ながラジオ" not in e for v in srv.experience_index.values() if isinstance(v, list) for e in v if isinstance(e, str))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見ずに寝た")
post("いや、雑誌を読んだ")
game1098_zuni_safe = srv.experience_index.get("寝") == ["昨日映画を見ずに寝た"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読んだ")
post("いや、雑誌を読んだ")
game1098_techain = srv.experience_index.get("雑誌") == ["昨日映画を見て雑誌を読んだ"]
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1098_saved_index)
srv.knowledge_index.update(game1098_saved_knowledge)
game1098_ok = all((game1098_nagara_safe, game1098_zuni_safe, game1098_techain))
print("game1098_subordinate_chain_guard_ok:", game1098_ok)

#1097 chain object correction。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1097_chain_object_correction_ok": game1097_ok,'''
new3='''    "game1098_subordinate_chain_guard_ok": game1098_ok,
    "game1097_chain_object_correction_ok": game1097_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1098 inserted')
