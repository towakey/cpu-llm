from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1113 chain adjunct correction。'''
new='''#1114 chain-clause cancellation pairing。`いや、本を読まなかった`がchain/nagara surfaceの
# non-initial clauseに届かずhonest-None——撤回したはずのpositive memoryが生存し続ける状態。
# object+を anchor+lenient matcher照合でretraction開通、初期clause pathと同じセマンティクス
# (surface全体をnegative writeでsupersede)。映画/本/音楽/走り/手紙は確立済み。
import copy as _copy1114
game1114_saved_index = _copy1114.deepcopy(dict(srv.experience_index))
game1114_saved_knowledge = _copy1114.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読んだ")
game1114_chain = post("いや、本を読まなかった")
game1114_chain_keys = sorted(k for k in srv.experience_index if not k.startswith("__"))
game1114_chain_surface = srv.experience_index.get("本")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日走りながら音楽を聞いた")
game1114_nagara = post("いや、音楽を聞かなかった")
game1114_nagara_surface = srv.experience_index.get("音楽")
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日映画を見て本を読んだ")
game1114_unrelated = post("いや、手紙を書かなかった")
game1114_unrelated_surface = srv.experience_index.get("本")
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1114_saved_index)
srv.knowledge_index.update(game1114_saved_knowledge)
game1114_ok = all((
    game1114_chain == "はい。",
    game1114_chain_surface == ["昨日本を読まなかった"],
    game1114_nagara == "はい。",
    game1114_nagara_surface == ["昨日音楽を聞かなかった"],
    game1114_unrelated != "はい。" or game1114_unrelated_surface == ["昨日映画を見て本を読んだ"],
    game1114_unrelated_surface == ["昨日映画を見て本を読んだ"],
))
print("game1114_chain_cancellation_pairing_ok:", game1114_ok)

#1113 chain adjunct correction。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1113_chain_adjunct_correction_ok": game1113_ok,'''
new3='''    "game1114_chain_cancellation_pairing_ok": game1114_ok,
    "game1113_chain_adjunct_correction_ok": game1113_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1114 inserted')
