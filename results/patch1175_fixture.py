from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1174 mimetic/adverb manner slot拡張。'''
new='''#1175 adverb-morphology drop-wo guard。open class問題の構造closure——未収録adverbが
# `Xを泳いだ`fake object corruption化するclassをall-hiraganaり/く末尾の構造判別でhonest-None化。
# きっぱり/きちんとはmanner slot収録でcoverage。
import copy as _copy1175
game1175_saved_index = _copy1175.deepcopy(dict(srv.experience_index))
game1175_saved_knowledge = _copy1175.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日きっぱり泳いだ")
game1175_a = dict((k, list(v)) for k, v in srv.experience_index.items() if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
game1175_b_resp = post("昨日すっぱり泳いだ")
game1175_b_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画見た")
game1175_c = dict((k, list(v)) for k, v in srv.experience_index.items() if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日パン食べた")
game1175_d = dict((k, list(v)) for k, v in srv.experience_index.items() if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1175_saved_index)
srv.knowledge_index.update(game1175_saved_knowledge)
game1175_ok = all((
    game1175_a == {"泳ぎ": ["昨日きっぱり泳いだ"]},
    game1175_b_resp.startswith("すみません") and game1175_b_keys == [],
    game1175_c == {"映画": ["昨日映画を見た"]},
    game1175_d == {"パン": ["昨日パンを食べた"]},
))
print("game1175_adverb_morphology_guard_ok:", game1175_ok)

#1174 mimetic/adverb manner slot拡張。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1174_mimetic_manner_slot_ok": game1174_ok,'''
new3='''    "game1175_adverb_morphology_guard_ok": game1175_ok,
    "game1174_mimetic_manner_slot_ok": game1174_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1175 inserted')
