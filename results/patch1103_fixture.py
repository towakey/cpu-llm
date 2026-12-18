from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1102 chain first-clause adjunct extraction+place-で fusion修正。'''
new='''#1103 adjunct-tolerant clause entailment。canonical reorderingがcompanion/placeをclause内に移す
# (`映画を母と見て`)ため、#1088のcontiguous substring照合はadjunct付きchainで全滅していた——
# `昨日母と映画を見て本を読んだ`に`昨日映画を見た？`もwh-query`誰と映画を見た？`もdenial。
# adjunctをparticle終端noun chunk/quantityとしてskip可能に——objectsはその形状にmatchしないため
# unambiguous。wh-queryはwh-word strip+echo設計で無償開通(surfaceがcompanion/placeを運ぶ)。
# purpose guard(#1007)はassertive-ending guardで無傷。母/計測館/映画/本は確立済み。
import copy as _copy1103
game1103_saved_index = _copy1103.deepcopy(dict(srv.experience_index))
game1103_saved_knowledge = _copy1103.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母と映画を見て本を読んだ")
game1103_clause = post("昨日映画を見た？")
game1103_wh = post("昨日誰と映画を見た？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日計測館で映画を見て本を読んだ")
game1103_place_clause = post("昨日映画を見た？")
game1103_place_wh = post("昨日どこで映画を見た？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見に計測館に行った")
game1103_purpose_guard = post("昨日映画を見た？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1103_saved_index)
srv.knowledge_index.update(game1103_saved_knowledge)
game1103_ok = all((
    game1103_clause == "昨日映画を母と見て本を読んだ。",
    game1103_wh == "昨日映画を母と見て本を読んだ。",
    game1103_place_clause == "昨日映画を計測館で見て本を読んだ。",
    game1103_place_wh == "昨日映画を計測館で見て本を読んだ。",
    game1103_purpose_guard == "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。",
))
print("game1103_adjunct_clause_entailment_ok:", game1103_ok)

#1102 chain first-clause adjunct extraction+place-で fusion修正。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1102_chain_firstclause_adjunct_ok": game1102_ok,'''
new3='''    "game1103_adjunct_clause_entailment_ok": game1103_ok,
    "game1102_chain_firstclause_adjunct_ok": game1102_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1103 inserted')
