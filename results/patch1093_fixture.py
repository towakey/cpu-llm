from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1092 time+adjunct simultaneous correction。'''
new='''#1093 objectless adjunct correction(input inheritance)。`昨日計測館で映画を見た`後の`いや、家で見た`は
# object不在のfragmentで、standalone write化するとfake stem topic`見`のmangled eventになり訂正対象も
# 生存するcorruptionだった。`を`を持たない訂正inputをadjunct+action fragmentとしてparseし、actionが
# 隣接eventと一致すればobject/timeをinheritしてadjunct_replace。time付きfragmentは対象外。
# 副次発見: action-mismatch fragment(`いや、家で読んだ`)はpre-existingのobject_replace corruption
# (`昨日家で読んを計測館で見た`)でmainでも再現——backlog記録。
# 計測館/家/母/父/手紙/友達/映画は確立済み。
import copy as _copy1093
game1093_saved_index = _copy1093.deepcopy(dict(srv.experience_index))
game1093_saved_knowledge = _copy1093.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館で映画を見た")
game1093_corr = post("いや、家で見た")
game1093_place = srv.experience_index.get("映画") == ["昨日映画を家で見た"] and srv.experience_index.get("家") == ["昨日映画を家で見た"] and "見" not in srv.experience_index
game1093_exact = post("昨日家で映画を見た？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母に手紙を送った")
post("いや、父に送った")
game1093_recip = srv.experience_index.get("手紙") == ["昨日手紙を父に送った"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母と映画を見た")
post("いや、友達と見た")
game1093_companion = srv.experience_index.get("映画") == ["昨日映画を友達と見た"]
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1093_saved_index)
srv.knowledge_index.update(game1093_saved_knowledge)
game1093_ok = all((
    game1093_place, game1093_recip, game1093_companion,
    game1093_exact == "昨日映画を家で見た。",
    game1093_corr == "はい。",
))
print("game1093_objectless_adjunct_correction_ok:", game1093_ok)

#1092 time+adjunct simultaneous correction。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1092_time_adjunct_correction_ok": game1092_ok,'''
new3='''    "game1093_objectless_adjunct_correction_ok": game1093_ok,
    "game1092_time_adjunct_correction_ok": game1092_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1093 inserted')
