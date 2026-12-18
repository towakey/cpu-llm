from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1106 nagara main-clause adjunct slot。'''
new='''#1107 tari chain object correction boundary。clause object regexがconnective境界を要求せず
# greedy captureがたり connectiveを跨ぎ`見たり本`をobject誤認——置換で第一clause消失+二重を
# (`映画を雑誌を読んだりした`)のsemantic corruption。^/て/で/たり境界anchor追加。
# 映画/本/雑誌は確立済み。
import copy as _copy1107
game1107_saved_index = _copy1107.deepcopy(dict(srv.experience_index))
game1107_saved_knowledge = _copy1107.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見たり本を読んだりした")
game1107_corr = post("いや、雑誌を読んだ")
game1107_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1107_magazine = post("雑誌の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読んだ")
game1107_te_corr = post("いや、雑誌を読んだ")
game1107_te_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1107_saved_index)
srv.knowledge_index.update(game1107_saved_knowledge)
game1107_ok = all((
    game1107_corr == "はい。",
    game1107_keys == ["映画", "雑誌"],
    game1107_magazine == "昨日映画を見たり雑誌を読んだりした。",
    game1107_te_corr == "はい。",
    game1107_te_keys == ["映画", "雑誌"],
))
print("game1107_tari_correction_boundary_ok:", game1107_ok)

#1106 nagara main-clause adjunct slot。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1106_nagara_mainadjunct_ok": game1106_ok,'''
new3='''    "game1107_tari_correction_boundary_ok": game1107_ok,
    "game1106_nagara_mainadjunct_ok": game1106_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1107 inserted')
