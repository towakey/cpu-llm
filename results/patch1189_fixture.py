from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1188 clock-until guard。'''
new='''#1189 recipient-attributive stranding。`昨日母への手紙を書いた`のbroken surface`の手紙を母へ書いた`
# corruption——place captureでconnector のがtopicにstranding。place/event write無退行必須。
import copy as _copy1189
game1189_saved_index = _copy1189.deepcopy(dict(srv.experience_index))
game1189_saved_knowledge = _copy1189.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母への手紙を書いた")
game1189_a_surface = srv.experience_index.get("手紙")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母への手紙を送った")
game1189_b_surface = srv.experience_index.get("手紙")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日東京への切符を買った")
game1189_c_surface = srv.experience_index.get("切符")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館で映画を見た")
game1189_d_surface = srv.experience_index.get("映画")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母の手紙を読んだ")
game1189_e_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1189_saved_index)
srv.knowledge_index.update(game1189_saved_knowledge)
game1189_ok = all((
    game1189_a_surface == ["昨日手紙を母へ書いた"],
    game1189_b_surface == ["昨日手紙を母へ送った"],
    game1189_c_surface == ["昨日切符を東京へ買った"],
    game1189_d_surface == ["昨日映画を計測館で見た"],
    game1189_e_keys == ["母の手紙"],
))
print("game1189_recipient_stranding_ok:", game1189_ok)

#1188 clock-until guard。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1188_clock_until_guard_ok": game1188_ok,'''
new3='''    "game1189_recipient_stranding_ok": game1189_ok,
    "game1188_clock_until_guard_ok": game1188_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1189 inserted')
