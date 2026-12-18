from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1187 time word variant canonicalization。'''
new='''#1188 clock-until guard。`昨日3時まで映画を見た`のjunk key`まで映画`corruption——
# 設計意図honest-Noneが object frame captureで破られていた。canonical write無退行必須。
import copy as _copy1188
game1188_saved_index = _copy1188.deepcopy(dict(srv.experience_index))
game1188_saved_knowledge = _copy1188.deepcopy(dict(srv.knowledge_index))
for game1188_input in ("昨日3時まで映画を見た", "昨日3時まで泳いだ", "3時まで映画を見た"):
    srv.experience_index.clear()
    srv.knowledge_index.clear()
    game1188_resp = post(game1188_input)
    game1188_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
    if not (game1188_resp.startswith("すみません") and game1188_keys == []):
        game1188_bad = game1188_input
        break
else:
    game1188_bad = None
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日3時に映画を見た")
game1188_b_echo = post("映画の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日3時半に泳いだ")
game1188_c_echo = post("泳ぎの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1188_saved_index)
srv.knowledge_index.update(game1188_saved_knowledge)
game1188_ok = all((
    game1188_bad is None,
    game1188_b_echo == "昨日3時に映画を見た。",
    game1188_c_echo == "昨日3時半に泳いだ。",
))
print("game1188_clock_until_guard_ok:", game1188_ok)

#1187 time word variant canonicalization。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1187_time_variant_canonical_ok": game1187_ok,'''
new3='''    "game1188_clock_until_guard_ok": game1188_ok,
    "game1187_time_variant_canonical_ok": game1187_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1188 inserted')
