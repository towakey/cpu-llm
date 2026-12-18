from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1158 frequency/modal lead guard hole補修。'''
new='''#1159 wo-drop chain rewrite companion guard。`母と泳いで寝た`の`母とを泳いで寝た`nonsense
# を insertion+fake key corruption——wo-drop chain rewriteがcompanion particleをobject誤認。
# 泳ぎ/寝/母/ケーキ/帰り/資料は確立済み。
import copy as _copy1159
game1159_saved_index = _copy1159.deepcopy(dict(srv.experience_index))
game1159_saved_knowledge = _copy1159.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母と泳いで寝た")
game1159_a_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
game1159_a_q = post("泳ぎの経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日ケーキ買って帰った")
game1159_b_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1159_saved_index)
srv.knowledge_index.update(game1159_saved_knowledge)
game1159_ok = all((
    game1159_a_keys == {"泳ぎ": ["昨日母と泳いで寝た"], "母": ["昨日母と泳いで寝た"], "寝": ["昨日母と泳いで寝た"]},
    game1159_a_q == "昨日母と泳いで寝た。",
    game1159_b_keys == {"ケーキ": ["昨日ケーキを買って帰った"], "帰り": ["昨日ケーキを買って帰った"]},
))
print("game1159_wodrop_chain_companion_guard_ok:", game1159_ok)

#1158 frequency/modal lead guard hole補修。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1158_frequency_modal_guard_ok": game1158_ok,'''
new3='''    "game1159_wodrop_chain_companion_guard_ok": game1159_ok,
    "game1158_frequency_modal_guard_ok": game1158_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1159 inserted')
