from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1111 zuni main-clause adjunct slot。'''
new='''#1112 chain correction te/past stem bridging+first-clause rekey。訂正inputはpast-formだが
# chain non-final clauseはte-form——full-action matchは終端clauseにしか届かずfirst/middle clause
# 訂正はindependent write化+撤回clause生存のcorrection-ack without effectだった。te/pastは
# euphonic stemを共有(読ん+で/読ん+だ)するためstem+inflection境界lookaheadで全clause位置開通。
# 第一clause置換はprimary object変更のためrekey(token_rewrite precedent)——旧object bucketに
# 残るとquery denialのwrite-ack lying。映画/本/雑誌/手紙は確立済み。
import copy as _copy1112
game1112_saved_index = _copy1112.deepcopy(dict(srv.experience_index))
game1112_saved_knowledge = _copy1112.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読んだ")
game1112_cl1 = post("いや、雑誌を見た")
game1112_cl1_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1112_cl1_recall = post("雑誌の経験は？")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読んで手紙を書いた")
game1112_mid = post("いや、雑誌を読んだ")
game1112_mid_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読んだ")
game1112_final = post("いや、雑誌を読んだ")
game1112_final_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1112_saved_index)
srv.knowledge_index.update(game1112_saved_knowledge)
game1112_ok = all((
    game1112_cl1 == "はい。",
    game1112_cl1_keys == ["本", "雑誌"],
    game1112_cl1_recall == "昨日雑誌を見て本を読んだ。",
    game1112_mid == "はい。",
    game1112_mid_keys == ["映画", "雑誌", "手紙"],
    game1112_final == "はい。",
    game1112_final_keys == ["映画", "雑誌"],
))
print("game1112_chain_stem_bridging_ok:", game1112_ok)

#1111 zuni main-clause adjunct slot。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1111_zuni_mainadjunct_ok": game1111_ok,'''
new3='''    "game1112_chain_stem_bridging_ok": game1112_ok,
    "game1111_zuni_mainadjunct_ok": game1111_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1112 inserted')
