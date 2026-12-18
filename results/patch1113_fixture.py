from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1112 chain correction te/past stem bridging+first-clause rekey。'''
new='''#1113 chain adjunct correction。`いや、父と映画を見た`(object同一adjunctのみ異なる)がchain
# targetでaction mismatch fall-throughしindependent write+原本生存のcorrection-ack without effect。
# stem bridging+post-を/pre-object両shape検出——第二clause adjunctはwrite時にcanonical化されず
# pre-object位置のまま。topic分岐前に統合(第二clause objectはprimaryと不一致で別branchのため)。
# multi-を guardでplain single-clauseは専用adjunct_replace pathを維持。映画/本/母/父/手紙は確立済み。
import copy as _copy1113
game1113_saved_index = _copy1113.deepcopy(dict(srv.experience_index))
game1113_saved_knowledge = _copy1113.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日母と映画を見て本を読んだ")
game1113_cl1 = post("いや、父と映画を見た")
game1113_cl1_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1113_cl1_surface = srv.experience_index.get("映画")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て母と本を読んだ")
game1113_cl2 = post("いや、父と本を読んだ")
game1113_cl2_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1113_cl2_surface = srv.experience_index.get("映画")
game1113_cl2_mother = post("母の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1113_saved_index)
srv.knowledge_index.update(game1113_saved_knowledge)
game1113_ok = all((
    game1113_cl1 == "はい。",
    game1113_cl1_keys == ["映画", "本", "父"],
    game1113_cl1_surface == ["昨日映画を父と見て本を読んだ"],
    game1113_cl2 == "はい。",
    game1113_cl2_keys == ["映画", "本", "父"],
    game1113_cl2_surface == ["昨日映画を見て父と本を読んだ"],
    game1113_cl2_mother == "母の経験はまだ覚えていません。",
))
print("game1113_chain_adjunct_correction_ok:", game1113_ok)

#1112 chain correction te/past stem bridging+first-clause rekey。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1112_chain_stem_bridging_ok": game1112_ok,'''
new3='''    "game1113_chain_adjunct_correction_ok": game1113_ok,
    "game1112_chain_stem_bridging_ok": game1112_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1113 inserted')
