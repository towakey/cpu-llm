from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1173 passive agent extraction。'''
new='''#1174 mimetic/adverb manner slot拡張。`ばたばた走った`の`ばたばたを`fake object corruption、
# `のんびり泳いだ`の`んびり`non-word key corruption、`軽く泳いだ`の同corruption——EVENT_QUANTITY_COREの
# manner slot未収録語がdrop-wo frameへ漏れるclass。泳ぎ/走り/読みは確立済み。
import copy as _copy1174
game1174_saved_index = _copy1174.deepcopy(dict(srv.experience_index))
game1174_saved_knowledge = _copy1174.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日ばたばた走った")
game1174_a = dict((k, list(v)) for k, v in srv.experience_index.items() if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日のんびり泳いだ")
game1174_b = dict((k, list(v)) for k, v in srv.experience_index.items() if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日軽く泳いだ")
game1174_c = dict((k, list(v)) for k, v in srv.experience_index.items() if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日じっくり読んだ")
game1174_d = dict((k, list(v)) for k, v in srv.experience_index.items() if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1174_saved_index)
srv.knowledge_index.update(game1174_saved_knowledge)
game1174_ok = all((
    game1174_a == {"走り": ["昨日ばたばた走った"]},
    game1174_b == {"泳ぎ": ["昨日のんびり泳いだ"]},
    game1174_c == {"泳ぎ": ["昨日軽く泳いだ"]},
    game1174_d == {"読み": ["昨日じっくり読んだ"]},
))
print("game1174_mimetic_manner_slot_ok:", game1174_ok)

#1173 passive agent extraction。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1173_passive_agent_ok": game1173_ok,'''
new3='''    "game1174_mimetic_manner_slot_ok": game1174_ok,
    "game1173_passive_agent_ok": game1173_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1174 inserted')
