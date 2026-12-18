from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
old='''#1124 chain cancellation recomposition。'''
new='''#1125 nagara cancellation recomposition。`走りながら音楽を聞いた`+`いや、音楽を聞かなかった`で
# simultaneous stem activity(#1082で独立assertionと設計済み)がchain surfaceごと消失するdata loss。
# continuative stemのcasual past reverse map(lexiconのtari/compound汚染をshort plain-past filterで
# 除去)で`昨日走った`へ再構成。rekeyはparse_event_writeで残surfaceの正しいprimaryへ——te-chain
# scanはintransitive remainderを扱えない。走り/泳ぎ/音楽/映画/本は確立済み。
import copy as _copy1125
game1125_saved_index = _copy1125.deepcopy(dict(srv.experience_index))
game1125_saved_knowledge = _copy1125.deepcopy(dict(srv.knowledge_index))
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日走りながら音楽を聞いた")
game1125_cancel = post("いや、音楽を聞かなかった")
game1125_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
post("昨日泳ぎながら音楽を聞いた")
game1125_oyogi = post("いや、音楽を聞かなかった")
game1125_oyogi_keys = {k: list(v) for k, v in srv.experience_index.items() if not k.startswith("__")}
srv.experience_index.clear()
srv.knowledge_index.clear()
srv.experience_index.update(game1125_saved_index)
srv.knowledge_index.update(game1125_saved_knowledge)
game1125_ok = all((
    game1125_cancel == "はい。",
    game1125_keys == {"走り": ["昨日走った"], "音楽": ["昨日音楽を聞かなかった"]},
    game1125_oyogi == "はい。",
    game1125_oyogi_keys == {"泳ぎ": ["昨日泳いだ"], "音楽": ["昨日音楽を聞かなかった"]},
))
print("game1125_nagara_cancellation_recomposition_ok:", game1125_ok)

#1124 chain cancellation recomposition。'''
assert s.count(old)==1
s=s.replace(old,new,1)
old3='''    "game1124_chain_cancellation_recomposition_ok": game1124_ok,'''
new3='''    "game1125_nagara_cancellation_recomposition_ok": game1125_ok,
    "game1124_chain_cancellation_recomposition_ok": game1124_ok,'''
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1125 inserted')
