from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1134 object correction candidate scan。'''
new='''#1135 adjunct correction candidate scan。adjunct訂正も同adjacency gap(scan 33-A)——cancellation後
# remainderへの`いや、父と映画を見た`がack+timeless独立write化。inputはobject+action+adjunctを完全
# 指定——same object+same bare action+different adjunct exactly-oneで一意。object scanと独立分岐に
# 再配置(no-adjunct guardはobject scanのみに)。映画/本/母/父は確立済み。
import copy as _copy1135
game1135_saved_index = _copy1135.deepcopy(dict(srv.experience_index))
game1135_saved_knowledge = _copy1135.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母と映画を見て本を読んだ")
post("いや、本を読まなかった")
game1135_corr = post("いや、父と映画を見た")
game1135_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1135_saved_index)
srv.knowledge_index.update(game1135_saved_knowledge)
game1135_ok = all((
    game1135_corr == "はい。",
    game1135_keys == {"映画": ["昨日映画を父と見た"], "父": ["昨日映画を父と見た"], "本": ["昨日本を読まなかった"]},
))
print("game1135_adjunct_correction_candidate_scan_ok:", game1135_ok)

#1134 object correction candidate scan。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1134_object_correction_candidate_scan_ok": game1134_ok,'''
new3='''    "game1135_adjunct_correction_candidate_scan_ok": game1135_ok,
    "game1134_object_correction_candidate_scan_ok": game1134_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1135 inserted')
