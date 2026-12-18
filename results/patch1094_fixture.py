from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1093 objectless adjunct correction(input inheritance)。'''
new='''#1094 bare-da verb-past ambiguity guard。`昨日計測館で映画を見た`後の`いや、家で読んだ`がbare_object
# regex(`Xだ`)に誤matchし、phantom object`家で読ん`でobject_replaceが発火して`昨日家で読んを計測館で見た`
# 化するpre-existing corruption(scan 9/#1093で発見)。bare `Xだ`はgodan verb plain-past(読んだ/泳いだは
# だ終端)とambiguous——verb-euphonic終端(ん/い/び/ぎ)のbare-だをreject。`だった`/`です`はunambiguousで
# full noun coverage維持、casual`パンだ`はdocumented casualty。マフィン/スコーン/パン/本は確立済み。
import copy as _copy1094
game1094_saved_index = _copy1094.deepcopy(dict(srv.experience_index))
game1094_saved_knowledge = _copy1094.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館で映画を見た")
game1094_corr = post("いや、家で読んだ")
game1094_nocorrupt = srv.experience_index.get("映画") == ["昨日映画を計測館で見た"] and "家で読ん" not in srv.experience_index
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日マフィンを食べた")
post("いや、パンだった")
game1094_copula_ta = srv.experience_index.get("パン") == ["昨日パンを食べた"]
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日マフィンを食べた")
post("いや、スコーンだ")
game1094_copula_da = srv.experience_index.get("スコーン") == ["昨日スコーンを食べた"]
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1094_saved_index)
srv.knowledge_index.update(game1094_saved_knowledge)
game1094_ok = all((
    game1094_nocorrupt, game1094_copula_ta, game1094_copula_da,
    game1094_corr == "はい。",
))
print("game1094_bare_da_verb_past_guard_ok:", game1094_ok)

#1093 objectless adjunct correction(input inheritance)。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1093_objectless_adjunct_correction_ok": game1093_ok,'''
new3='''    "game1094_bare_da_verb_past_guard_ok": game1094_ok,
    "game1093_objectless_adjunct_correction_ok": game1093_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1094 inserted')
