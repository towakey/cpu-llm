from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1103 adjunct-tolerant clause entailment。'''
new='''#1104 chain surface correction first-を split。adjunct/object/add correction applicationは
# rsplit("を",1)でsplit——chain surfaceでは最終clauseでsplitし`本を父と読んだ`のsemantic corruption。
# 第一をsplitに統一——actionsはをを含まないためsingle-clauseでは同一結果、chainでは正しく
# 第一clause位置へrewrite。母/父/手紙/映画/本/家/計測館は確立済み。
import copy as _copy1104
game1104_saved_index = _copy1104.deepcopy(dict(srv.experience_index))
game1104_saved_knowledge = _copy1104.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母と映画を見て本を読んだ")
game1104_corr = post("いや、父と映画を見て本を読んだ")
game1104_mother = post("母の経験は？")
game1104_father = post("父の経験は？")
game1104_surface = srv.experience_index.get("映画")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1104_saved_index)
srv.knowledge_index.update(game1104_saved_knowledge)
game1104_ok = all((
    game1104_corr == "はい。",
    game1104_surface == ["昨日映画を父と見て本を読んだ"],
    game1104_mother == "母の経験はまだ覚えていません。",
    game1104_father == "昨日映画を父と見て本を読んだ。",
))
print("game1104_chain_correction_firstwo_ok:", game1104_ok)

#1103 adjunct-tolerant clause entailment。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1103_adjunct_clause_entailment_ok": game1103_ok,'''
new3='''    "game1104_chain_correction_firstwo_ok": game1104_ok,
    "game1103_adjunct_clause_entailment_ok": game1103_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1104 inserted')
