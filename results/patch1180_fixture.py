from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1179 disjunctive suru guard。'''
new='''#1180 chained payment te-form guard。`パンを買って100円払った`の`買ってを100円払った`garbage surface
# corruption——payment reorderがte-form connectiveをpurpose誤認。電気代/パン/映画は確立済みor新規noun。
import copy as _copy1180
game1180_saved_index = _copy1180.deepcopy(dict(srv.experience_index))
game1180_saved_knowledge = _copy1180.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日パンを買って100円払った")
game1180_a_surface = srv.experience_index.get("パン")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て100円払った")
game1180_b_surface = srv.experience_index.get("映画")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日電気代5000円払った")
game1180_c_surface = srv.experience_index.get("電気代")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日パンに100円払った")
game1180_d_surface = srv.experience_index.get("パン")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1180_saved_index)
srv.knowledge_index.update(game1180_saved_knowledge)
game1180_ok = all((
    game1180_a_surface == ["昨日パンを買って100円払った"],
    game1180_b_surface == ["昨日映画を見て100円払った"],
    game1180_c_surface == ["昨日電気代を5000円払った"],
    game1180_d_surface == ["昨日100円をパンに払った"],
))
print("game1180_chained_payment_guard_ok:", game1180_ok)

#1179 disjunctive suru guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1179_disjunctive_suru_guard_ok": game1179_ok,'''
new3='''    "game1180_chained_payment_guard_ok": game1180_ok,
    "game1179_disjunctive_suru_guard_ok": game1179_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1180 inserted')
